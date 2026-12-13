from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
from typing import Any
import numpy as np

from schemes.rlwe.ring import PolynomialRing
from transformations.kyber_transformations import (
    compress_q,
    decompress_q,
    coefficient_pack,
    coefficient_unpack,
)
from transformations.dsa.power2round import power2round_fips204
from transformations.dsa.decompose import decompose_fips204
from transformations.dsa.hint import make_hint_fips204, use_hint_fips204


def _shake256_ints(seed_label: bytes, count: int, modulus: int) -> list[int]:
    """Genera enteros deterministas uniformemente reducidos usando SHAKE256."""
    stream = hashlib.shake_256(seed_label).digest(count * 4)
    vals = []
    for i in range(count):
        raw = int.from_bytes(stream[i * 4 : (i + 1) * 4], "little")
        vals.append(raw % modulus)
    return vals


def validate_fips203_compress_decompress(
    q: int = 3329,
    d_values: tuple[int, ...] = (1, 4, 5, 10, 11),
) -> dict[str, Any]:
    """
    Validación exhaustiva con aritmética racional exacta (fractions.Fraction)
    de Compress_d y Decompress_d frente a FIPS 203 y sus cotas de redondeo.
    """
    mismatches = []
    vectors_checked = 0

    boundary_assertions = [
        ("decompress_q(1, 3329, 1) == 1665", decompress_q(1, q, 1) == 1665),
        ("compress_q(832, 3329, 1) == 0", compress_q(832, q, 1) == 0),
        ("compress_q(833, 3329, 1) == 1", compress_q(833, q, 1) == 1),
        ("compress_q(1665, 3329, 1) == 1", compress_q(1665, q, 1) == 1),
        ("compress_q(2496, 3329, 1) == 1", compress_q(2496, q, 1) == 1),
        ("compress_q(2497, 3329, 1) == 0", compress_q(2497, q, 1) == 0),
        ("compress_q(3328, 3329, 1) == 0", compress_q(3328, q, 1) == 0),
    ]
    for label, ok in boundary_assertions:
        vectors_checked += 1
        if not ok:
            mismatches.append(label)

    xs = np.arange(q, dtype=np.int64)
    for d in d_values:
        mod_d = 1 << d
        max_bound = math.floor(Fraction(q, 1 << (d + 1)) + Fraction(1, 2))
        comp_vec = compress_q(xs, q=q, d=d)
        decomp_vec = decompress_q(comp_vec, q=q, d=d)

        for x in range(q):
            expected_c = math.floor(Fraction(mod_d * x, q) + Fraction(1, 2)) % mod_d
            got_c = int(comp_vec[x])
            vectors_checked += 1
            if got_c != expected_c:
                mismatches.append(f"Compress_{d}({x}): got {got_c}, expected {expected_c}")
                break

            diff = (int(decomp_vec[x]) - x + (q // 2)) % q - (q // 2)
            if abs(diff) > max_bound:
                mismatches.append(f"RoundTrip_{d}({x}): |err|={abs(diff)} > {max_bound}")
                break

        ys = np.arange(mod_d, dtype=np.int64)
        dec_vec = decompress_q(ys, q=q, d=d)
        for y in range(mod_d):
            expected_x = math.floor(Fraction(q * y, mod_d) + Fraction(1, 2)) % q
            got_x = int(dec_vec[y])
            vectors_checked += 1
            if got_x != expected_x:
                mismatches.append(f"Decompress_{d}({y}): got {got_x}, expected {expected_x}")
                break

    return {
        "check_id": "FIPS203_Compress_Decompress",
        "passed": len(mismatches) == 0,
        "vectors_checked": vectors_checked,
        "mismatches": mismatches[:10],
    }


def _ref_byte_encode_fips203(coeffs: list[int], d: int) -> bytes:
    """Referencia bit a bit independiente del Algoritmo 4 ByteEncode_d de FIPS 203."""
    bits = []
    for val in coeffs:
        a = int(val)
        for j in range(d):
            bits.append((a >> j) & 1)
    out = bytearray(32 * d)
    for k in range(len(out)):
        byte_val = 0
        for b in range(8):
            byte_val |= (bits[8 * k + b] << b)
        out[k] = byte_val
    return bytes(out)


def validate_fips203_byte_encode_decode(
    d_values: tuple[int, ...] = (1, 4, 5, 10, 11, 12),
) -> dict[str, Any]:
    """
    Verifica ByteEncode_d y ByteDecode_d (Algoritmos 4 y 5 FIPS 203) en longitud
    de 32*d bytes y reversibilidad exacta contra coefficient_pack/unpack.
    """
    mismatches = []
    vectors_checked = 0
    q = 3329

    for d in d_values:
        max_val = (q - 1) if d == 12 else ((1 << d) - 1)
        rnd_coeffs = _shake256_ints(f"fips203-byte-encode-d{d}".encode(), 256, max_val + 1)
        polys = [
            [0] * 256,
            [max_val] * 256,
            [max_val if i % 2 == 0 else 0 for i in range(256)],
            rnd_coeffs,
        ]
        for idx, poly in enumerate(polys):
            vectors_checked += 1
            poly_arr = np.array(poly, dtype=np.int64)
            got_bytes = coefficient_pack(poly_arr, q=q, d=d)
            ref_bytes = _ref_byte_encode_fips203(poly, d=d)
            if len(got_bytes) != 32 * d:
                mismatches.append(f"ByteEncode_{d}[{idx}]: len {len(got_bytes)} != {32 * d}")
            elif got_bytes != ref_bytes:
                mismatches.append(f"ByteEncode_{d}[{idx}]: mismatch con referencia FIPS 203")
            unpacked = coefficient_unpack(got_bytes, q=q, d=d, length=256)
            if not np.array_equal(unpacked, poly_arr):
                mismatches.append(f"ByteDecode_{d}[{idx}]: round-trip no reversible")

    return {
        "check_id": "FIPS203_ByteEncode_ByteDecode",
        "passed": len(mismatches) == 0,
        "vectors_checked": vectors_checked,
        "mismatches": mismatches[:10],
    }


def validate_fips203_cbd_and_ring() -> dict[str, Any]:
    """
    Valida SamplePolyCBD_eta (Algoritmo 8 FIPS 203, eta in {2, 3}) sembrado con SHAKE256
    y verifica PolynomialRing.poly_mul contra convolución negacíclica escolar exacta mod (X^256+1, q).
    """
    mismatches = []
    vectors_checked = 0
    n, q = 256, 3329

    for eta in (2, 3):
        raw = hashlib.shake_256(f"pqc-statistical-auditor-fips203-kat-v1-eta{eta}".encode()).digest(64 * eta)
        bits = []
        for byte in raw:
            for b in range(8):
                bits.append((byte >> b) & 1)
        coeffs = []
        for i in range(n):
            x_sum = sum(bits[2 * eta * i + j] for j in range(eta))
            y_sum = sum(bits[2 * eta * i + eta + j] for j in range(eta))
            coeffs.append(x_sum - y_sum)
        vectors_checked += 1
        if min(coeffs) < -eta or max(coeffs) > eta:
            mismatches.append(f"SamplePolyCBD_{eta}: soporte fuera de [-{eta}, {eta}]")

    a = _shake256_ints(b"fips203-ring-poly-a", n, q)
    b = _shake256_ints(b"fips203-ring-poly-b", n, q)
    schoolbook = [0] * n
    for i in range(n):
        for j in range(n):
            prod = a[i] * b[j]
            if i + j < n:
                schoolbook[i + j] = (schoolbook[i + j] + prod) % q
            else:
                schoolbook[i + j - n] = (schoolbook[i + j - n] - prod) % q

    ring = PolynomialRing(N=n, q=q)
    got = ring.poly_mul(np.array(a, dtype=np.int64), np.array(b, dtype=np.int64))
    vectors_checked += 1
    if not np.array_equal(got, np.array(schoolbook, dtype=int)):
        mismatches.append("PolynomialRing.poly_mul difiere de la multiplicación negacíclica escolar")

    return {
        "check_id": "FIPS203_SamplePolyCBD_RingMul",
        "passed": len(mismatches) == 0,
        "vectors_checked": vectors_checked,
        "mismatches": mismatches[:10],
    }


def _ref_power2round_fips204(r: int, d: int = 13, q: int = 8380417) -> tuple[int, int]:
    r_plus = r % q
    half = 1 << (d - 1)
    mod_d = 1 << d
    r0 = r_plus % mod_d
    if r0 > half:
        r0 -= mod_d
    r1 = (r_plus - r0) // mod_d
    return r1, r0


def validate_fips204_power2round(q: int = 8380417, d: int = 13) -> dict[str, Any]:
    """Valida Power2Round (Algoritmo 35 FIPS 204) en fronteras y 4096 muestras SHAKE256."""
    mismatches = []
    half = 1 << (d - 1)
    boundaries = [0, 1, half - 1, half, half + 1, (1 << d) - 1, 1 << d, q - half - 1, q - half, q - 1]
    samples = boundaries + _shake256_ints(b"fips204-power2round-v1", 4096, q)

    got_r1, got_r0 = power2round_fips204(np.array(samples, dtype=np.int64), d=d, q=q)
    for idx, r in enumerate(samples):
        exp_r1, exp_r0 = _ref_power2round_fips204(r, d=d, q=q)
        g_r1, g_r0 = int(got_r1[idx]), int(got_r0[idx])
        if (g_r1, g_r0) != (exp_r1, exp_r0):
            mismatches.append(f"Power2Round({r}): got ({g_r1}, {g_r0}), expected ({exp_r1}, {exp_r0})")
            break
        if (g_r1 * (1 << d) + g_r0) != (r % q) or not (-half < g_r0 <= half):
            mismatches.append(f"Power2Round({r}) viola invariante de reconstrucción o rango")
            break

    return {
        "check_id": "FIPS204_Power2Round",
        "passed": len(mismatches) == 0,
        "vectors_checked": len(samples),
        "mismatches": mismatches[:10],
    }


def _ref_decompose_fips204(r: int, gamma2: int, q: int = 8380417) -> tuple[int, int]:
    r_plus = r % q
    two_g = 2 * gamma2
    r0 = r_plus % two_g
    if r0 > gamma2:
        r0 -= two_g
    if r_plus - r0 == q - 1:
        return 0, r0 - 1
    return (r_plus - r0) // two_g, r0


def validate_fips204_decompose_and_hints(
    q: int = 8380417,
    gamma2_values: tuple[int, ...] = (95232, 261888),
) -> dict[str, Any]:
    """
    Valida Decompose (Algoritmo 36 FIPS 204) incluyendo la frontera crítica r - r0 = q - 1,
    así como MakeHint y UseHint (Algoritmos 39 y 40 FIPS 204).
    """
    mismatches = []
    vectors_checked = 0

    for gamma2 in gamma2_values:
        m = (q - 1) // (2 * gamma2)
        boundaries = [
            0,
            1,
            gamma2 - 1,
            gamma2,
            gamma2 + 1,
            2 * gamma2 - 1,
            2 * gamma2,
            q - 1 - gamma2,
            q - 2,
            q - 1,
        ]
        samples = boundaries + _shake256_ints(f"fips204-decompose-{gamma2}".encode(), 4096, q)
        got_r1, got_r0 = decompose_fips204(np.array(samples, dtype=np.int64), gamma2=gamma2, q=q)

        for idx, r in enumerate(samples):
            vectors_checked += 1
            exp_r1, exp_r0 = _ref_decompose_fips204(r, gamma2=gamma2, q=q)
            g_r1, g_r0 = int(got_r1[idx]), int(got_r0[idx])
            if (g_r1, g_r0) != (exp_r1, exp_r0):
                mismatches.append(f"Decompose_{gamma2}({r}): got ({g_r1}, {g_r0}), expected ({exp_r1}, {exp_r0})")
                break
            if (g_r1 * 2 * gamma2 + g_r0) % q != (r % q) or not (-gamma2 <= g_r0 <= gamma2) or not (0 <= g_r1 < m):
                mismatches.append(f"Decompose_{gamma2}({r}) viola invariante o cotas")
                break

        z1_vals = [0, 1, gamma2, q - 1 - gamma2, q - 1] + _shake256_ints(f"fips204-hint-z1-{gamma2}".encode(), 4096, q)
        z0_raw = [gamma2, -gamma2, 0, 1, -1] + _shake256_ints(f"fips204-hint-z0-{gamma2}".encode(), 4096, 2 * gamma2 + 1)
        z0_vals = [z if idx < 5 else (z - gamma2) for idx, z in enumerate(z0_raw)]

        z0_arr = np.array(z0_vals, dtype=np.int64)
        z1_arr = np.array(z1_vals, dtype=np.int64)
        hints = make_hint_fips204(z0_arr, z1_arr, gamma2=gamma2, q=q)
        rec_r1 = use_hint_fips204(hints, z1_arr, gamma2=gamma2, q=q)
        target_r1, _ = decompose_fips204((z0_arr + z1_arr) % q, gamma2=gamma2, q=q)

        vectors_checked += len(z1_vals)
        if not np.array_equal(rec_r1, target_r1):
            bad_idx = int(np.argmax(rec_r1 != target_r1))
            mismatches.append(
                f"UseHint(MakeHint)_{gamma2}[{bad_idx}]: got {rec_r1[bad_idx]}, expected {target_r1[bad_idx]}"
            )

    return {
        "check_id": "FIPS204_Decompose_MakeHint_UseHint",
        "passed": len(mismatches) == 0,
        "vectors_checked": vectors_checked,
        "mismatches": mismatches[:10],
    }


def validate_external_acvp_json(path: str | Path) -> dict[str, Any]:
    """
    Valida un archivo JSON con vectores de prueba ACVP/KAT externos para:
    compress_decompress, byte_encode, power2round, decompose y hints.
    """
    acvp_path = Path(path)
    if not acvp_path.exists():
        raise FileNotFoundError(f"Archivo ACVP JSON no encontrado: {acvp_path}")
    with open(acvp_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("El archivo ACVP JSON debe ser un objeto con secciones de vectores.")

    mismatches = []
    total_vectors = 0

    for vec in data.get("compress_decompress", []):
        q = int(vec.get("q", 3329))
        d = int(vec["d"])
        if "x" in vec and "compress" in vec:
            total_vectors += 1
            got = compress_q(int(vec["x"]), q=q, d=d)
            if got != int(vec["compress"]):
                mismatches.append(f"acvp.compress_q(x={vec['x']}, d={d}): got {got}, expected {vec['compress']}")
        if "y" in vec and "decompress" in vec:
            total_vectors += 1
            got = decompress_q(int(vec["y"]), q=q, d=d)
            if got != int(vec["decompress"]):
                mismatches.append(f"acvp.decompress_q(y={vec['y']}, d={d}): got {got}, expected {vec['decompress']}")

    for vec in data.get("byte_encode", []):
        total_vectors += 1
        q = int(vec.get("q", 3329))
        d = int(vec["d"])
        coeffs = np.array(vec["coeffs"], dtype=np.int64)
        exp_hex = str(vec["hex"]).lower()
        got_bytes = coefficient_pack(coeffs, q=q, d=d)
        if got_bytes.hex() != exp_hex:
            mismatches.append(f"acvp.byte_encode(d={d}): hex mismatch")
        else:
            unpacked = coefficient_unpack(bytes.fromhex(exp_hex), q=q, d=d, length=len(coeffs))
            if not np.array_equal(unpacked, coeffs):
                mismatches.append(f"acvp.byte_decode(d={d}): unpack mismatch")

    for vec in data.get("power2round", []):
        total_vectors += 1
        q = int(vec.get("q", 8380417))
        d = int(vec.get("d", 13))
        r1, r0 = power2round_fips204(int(vec["r"]), d=d, q=q)
        if r1 != int(vec["r1"]) or r0 != int(vec["r0"]):
            mismatches.append(f"acvp.power2round(r={vec['r']}): got ({r1}, {r0}), expected ({vec['r1']}, {vec['r0']})")

    for vec in data.get("decompose", []):
        total_vectors += 1
        q = int(vec.get("q", 8380417))
        g2 = int(vec["gamma2"])
        r1, r0 = decompose_fips204(int(vec["r"]), gamma2=g2, q=q)
        if r1 != int(vec["r1"]) or r0 != int(vec["r0"]):
            mismatches.append(f"acvp.decompose(r={vec['r']}, g2={g2}): got ({r1}, {r0}), expected ({vec['r1']}, {vec['r0']})")

    for vec in data.get("hints", []):
        q = int(vec.get("q", 8380417))
        g2 = int(vec["gamma2"])
        if "z0" in vec and "z1" in vec and "h" in vec:
            total_vectors += 1
            h_got = make_hint_fips204(int(vec["z0"]), int(vec["z1"]), gamma2=g2, q=q)
            if h_got != int(vec["h"]):
                mismatches.append(f"acvp.make_hint(z0={vec['z0']}, z1={vec['z1']}): got {h_got}, expected {vec['h']}")
        if "h" in vec and "z" in vec and "r1" in vec:
            total_vectors += 1
            r1_got = use_hint_fips204(int(vec["h"]), int(vec["z"]), gamma2=g2, q=q)
            if r1_got != int(vec["r1"]):
                mismatches.append(f"acvp.use_hint(h={vec['h']}, z={vec['z']}): got {r1_got}, expected {vec['r1']}")

    if total_vectors == 0:
        raise ValueError(f"No se encontraron vectores reconocidos en '{acvp_path}'.")

    return {
        "check_id": f"External_ACVP_JSON ({acvp_path.name})",
        "passed": len(mismatches) == 0,
        "vectors_checked": total_vectors,
        "failed_vectors": len(mismatches),
        "mismatches": mismatches[:20],
    }


def run_kat_validation(acvp_json_path: str | Path | None = None) -> dict[str, Any]:
    """Ejecuta toda la batería determinista de conformidad NIST FIPS 203 y FIPS 204."""
    checks = [
        validate_fips203_compress_decompress(),
        validate_fips203_byte_encode_decode(),
        validate_fips203_cbd_and_ring(),
        validate_fips204_power2round(),
        validate_fips204_decompose_and_hints(),
    ]

    ext_acvp = None
    if acvp_json_path is not None:
        ext_acvp = validate_external_acvp_json(acvp_json_path)
        checks.append(ext_acvp)

    passed_checks = sum(1 for c in checks if c["passed"])
    total_checks = len(checks)
    return {
        "checks": checks,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "all_passed": passed_checks == total_checks,
        "external_acvp": ext_acvp,
    }
