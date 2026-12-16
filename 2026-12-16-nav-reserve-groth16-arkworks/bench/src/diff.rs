//! Differential test: does an arkworks-based check accept and reject exactly the
//! same inputs as sp1_verifier::Groth16Verifier::verify (the call Post Fiat makes)?
//! Three columns: sp1-verifier, arkworks alone, arkworks behind the guard.
use crate::ark_conv::{load_ark_proof_from_bytes, load_ark_public_inputs_from_bytes, load_ark_groth16_verifying_key_from_bytes};
use ark_bn254::{Bn254, Fq, Fq2, G1Affine, G2Affine};
use ark_ec::AffineRepr;
use ark_ff::{BigInteger, PrimeField};
use ark_groth16::{prepare_verifying_key, Groth16, PreparedVerifyingKey};
use sp1_verifier::{
    blake3_hash, decode_sp1_vkey_hash, hash_public_inputs, hash_public_inputs_with_fn, sha256_hash,
    Groth16Verifier, GROTH16_VK_BYTES, VK_ROOT_BYTES,
};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;

pub const DEFAULT_VKEY: &str = "0x000c7271e0711abce0c61d293222fd4a144599a779db8cadadc4df35e31a4100";

fn sub_verify(proof: &[u8], pv: &[u8], vkey: &str) -> bool {
    Groth16Verifier::verify(proof, pv, vkey, &GROTH16_VK_BYTES).is_ok()
}

/// Mirrors Groth16Verifier::verify step for step, with arkworks doing the curve work.
fn ark_verify(proof: &[u8], pv: &[u8], vkey: &str, pvk: &PreparedVerifyingKey<Bn254>) -> bool {
    if proof.len() < 4 + 32 + 32 + 32 {
        return false;
    }
    if sha256_hash(&GROTH16_VK_BYTES)[..4] != proof[..4] {
        return false;
    }
    let Ok(vkey_hash) = decode_sp1_vkey_hash(vkey) else { return false };
    let exit: [u8; 32] = proof[4..36].try_into().unwrap();
    let root: [u8; 32] = proof[36..68].try_into().unwrap();
    let nonce: [u8; 32] = proof[68..100].try_into().unwrap();
    if root != *VK_ROOT_BYTES || exit != [0u8; 32] {
        return false;
    }
    let Ok(p) = load_ark_proof_from_bytes(&proof[100..]) else { return false };
    for digest in [hash_public_inputs(pv), hash_public_inputs_with_fn(pv, blake3_hash)] {
        let inputs = load_ark_public_inputs_from_bytes(&vkey_hash, &digest, &exit, &root, &nonce);
        if Groth16::<Bn254>::verify_proof(pvk, &p, &inputs).unwrap_or(false) {
            return true;
        }
    }
    false
}

/// The guard the patch puts in front of the arkworks loader, to match substrate-bn's
/// loader: every coordinate canonical (< q) and no all-zero (identity) point.
fn canonical_points(raw: &[u8]) -> bool {
    let q: [u8; 32] = Fq::MODULUS.to_bytes_be().try_into().unwrap();
    raw.len() == 256
        && raw.chunks(32).all(|c| c < &q[..])
        && raw[..64].iter().any(|b| *b != 0)
        && raw[64..192].iter().any(|b| *b != 0)
        && raw[192..].iter().any(|b| *b != 0)
}

pub fn ark_verify_guarded(proof: &[u8], pv: &[u8], vkey: &str, pvk: &PreparedVerifyingKey<Bn254>) -> bool {
    if proof.len() < 100 || !canonical_points(&proof[100..]) {
        return false;
    }
    ark_verify(proof, pv, vkey, pvk)
}

fn be32<F: PrimeField>(f: &F) -> [u8; 32] {
    f.into_bigint().to_bytes_be().try_into().unwrap()
}

/// a + b as 256-bit big-endian; None on overflow.
fn add_be(a: &[u8], b: &[u8; 32]) -> Option<[u8; 32]> {
    let mut out = [0u8; 32];
    let mut carry = 0u16;
    for i in (0..32).rev() {
        let s = a[i] as u16 + b[i] as u16 + carry;
        out[i] = s as u8;
        carry = s >> 8;
    }
    (carry == 0).then_some(out)
}

fn g1_bytes(p: &G1Affine) -> [u8; 64] {
    let mut b = [0u8; 64];
    b[..32].copy_from_slice(&be32(&p.x));
    b[32..].copy_from_slice(&be32(&p.y));
    b
}

fn g2_bytes(p: &G2Affine) -> [u8; 128] {
    let mut b = [0u8; 128];
    b[..32].copy_from_slice(&be32(&p.x.c1));
    b[32..64].copy_from_slice(&be32(&p.x.c0));
    b[64..96].copy_from_slice(&be32(&p.y.c1));
    b[96..].copy_from_slice(&be32(&p.y.c0));
    b
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

pub fn run(proof: &[u8], pv: &[u8], random_cases: usize) {
    // G16_VKEY overrides the program vkey so the second fixture can be run.
    #[allow(non_snake_case)]
    let VKEY: &'static str = Box::leak(std::env::var("G16_VKEY").unwrap_or_else(|_| DEFAULT_VKEY.to_string()).into_boxed_str());
    println!("program vkey {VKEY}");
    let vk = load_ark_groth16_verifying_key_from_bytes(&GROTH16_VK_BYTES).unwrap();
    let pvk = prepare_verifying_key(&vk);
    let q: [u8; 32] = Fq::MODULUS.to_bytes_be().try_into().unwrap();
    let raw = 100usize; // A at raw..raw+64, B at +64..+192, C at +192..+256
    let mut cases: Vec<(String, Vec<u8>, Vec<u8>, String)> = Vec::new();
    let mut push = |name: &str, p: Vec<u8>, v: Vec<u8>, k: &str| cases.push((name.into(), p, v, k.into()));

    push("valid proof, unchanged", proof.to_vec(), pv.to_vec(), VKEY);
    // Each proof coordinate + q (non-canonical field encodings of the same point).
    let coords = [("A.x", 0), ("A.y", 32), ("B.x1", 64), ("B.x0", 96), ("B.y1", 128), ("B.y0", 160), ("C.x", 192), ("C.y", 224)];
    for (name, off) in coords {
        let at = raw + off;
        if let Some(v) = add_be(&proof[at..at + 32], &q) {
            let mut p = proof.to_vec();
            p[at..at + 32].copy_from_slice(&v);
            push(&format!("{name} + q"), p, pv.to_vec(), VKEY);
        } else {
            println!("skip {name} + q: overflows 256 bits");
        }
    }
    // Zeroed points.
    for (name, lo, hi) in [("A zero", 0, 64), ("B zero", 64, 192), ("C zero", 192, 256), ("A,B,C zero", 0, 256)] {
        let mut p = proof.to_vec();
        p[raw + lo..raw + hi].fill(0);
        push(name, p, pv.to_vec(), VKEY);
    }
    // Negated and substituted points (valid curve points, wrong proof).
    let a = G1Affine::new_unchecked(Fq::from_be_bytes_mod_order(&proof[raw..raw + 32]), Fq::from_be_bytes_mod_order(&proof[raw + 32..raw + 64]));
    let c = G1Affine::new_unchecked(Fq::from_be_bytes_mod_order(&proof[raw + 192..raw + 224]), Fq::from_be_bytes_mod_order(&proof[raw + 224..raw + 256]));
    let bx = Fq2::new(Fq::from_be_bytes_mod_order(&proof[raw + 96..raw + 128]), Fq::from_be_bytes_mod_order(&proof[raw + 64..raw + 96]));
    let by = Fq2::new(Fq::from_be_bytes_mod_order(&proof[raw + 160..raw + 192]), Fq::from_be_bytes_mod_order(&proof[raw + 128..raw + 160]));
    let b = G2Affine::new_unchecked(bx, by);
    println!("decoded proof points on curve: A {} B {} C {}; B in subgroup {}", a.is_on_curve(), b.is_on_curve(), c.is_on_curve(), b.is_in_correct_subgroup_assuming_on_curve());
    for (name, lo, bytes) in [("A negated", 0, g1_bytes(&-a).to_vec()), ("C negated", 192, g1_bytes(&-c).to_vec()), ("B negated", 64, g2_bytes(&-b).to_vec()), ("A := C", 0, g1_bytes(&c).to_vec()), ("A := generator", 0, g1_bytes(&G1Affine::generator()).to_vec()), ("B := generator", 64, g2_bytes(&G2Affine::generator()).to_vec())] {
        let mut p = proof.to_vec();
        p[raw + lo..raw + lo + bytes.len()].copy_from_slice(&bytes);
        push(name, p, pv.to_vec(), VKEY);
    }
    // B on the twist curve but outside the prime-order subgroup.
    let mut found = 0;
    for i in 1u64..2000 {
        let x = Fq2::new(Fq::from(i), Fq::from(1u64));
        if let Some(pt) = G2Affine::get_point_from_x_unchecked(x, false) {
            if pt.is_on_curve() && !pt.is_in_correct_subgroup_assuming_on_curve() {
                let mut p = proof.to_vec();
                p[raw + 64..raw + 192].copy_from_slice(&g2_bytes(&pt));
                push(&format!("B on curve, not in subgroup (x0={i})"), p, pv.to_vec(), VKEY);
                found += 1;
                if found == 3 { break; }
            }
        }
    }
    // Lengths.
    push("proof truncated by 1", proof[..proof.len() - 1].to_vec(), pv.to_vec(), VKEY);
    let mut longer = proof.to_vec();
    longer.push(0);
    push("proof extended by 1 zero byte", longer, pv.to_vec(), VKEY);
    push("public values empty", proof.to_vec(), vec![], VKEY);
    let mut pv2 = pv.to_vec();
    pv2.push(0);
    push("public values extended by 1", proof.to_vec(), pv2, VKEY);
    // Top two bits of each coordinate's most significant byte. arkworks reads the
    // top bits of y as serialization flags (bit 7 sign, bit 6 infinity).
    for (name, off) in coords {
        for mask in [0x80u8, 0x40, 0xC0] {
            let mut p = proof.to_vec();
            p[raw + off] |= mask;
            push(&format!("{name} msb |= {mask:#04x}"), p, pv.to_vec(), VKEY);
        }
    }
    // Coordinates set to exactly q, q - 1, 0.
    let mut q_minus_1 = q;
    q_minus_1[31] -= 1;
    for (name, off) in coords {
        for (label, val) in [("q", q), ("q - 1", q_minus_1), ("0", [0u8; 32])] {
            let mut p = proof.to_vec();
            p[raw + off..raw + off + 32].copy_from_slice(&val);
            push(&format!("{name} := {label}"), p, pv.to_vec(), VKEY);
        }
    }
    // Other encodings a library might read as the point at infinity.
    let mut one = [0u8; 32];
    one[31] = 1;
    let mut inf_flag = [0u8; 32];
    inf_flag[0] = 0x40;
    for (name, lo) in [("A", 0usize), ("C", 192)] {
        let mut p = proof.to_vec();
        p[raw + lo..raw + lo + 32].fill(0);
        p[raw + lo + 32..raw + lo + 64].copy_from_slice(&one);
        push(&format!("{name} := (0, 1)"), p, pv.to_vec(), VKEY);
        let mut p = proof.to_vec();
        p[raw + lo..raw + lo + 32].fill(0);
        p[raw + lo + 32..raw + lo + 64].copy_from_slice(&inf_flag);
        push(&format!("{name} := (0, 0x40..00)"), p, pv.to_vec(), VKEY);
        let mut p = proof.to_vec();
        p[raw + lo + 32..raw + lo + 64].copy_from_slice(&inf_flag);
        push(&format!("{name} := (x, 0x40..00)"), p, pv.to_vec(), VKEY);
    }
    {
        let mut p = proof.to_vec();
        p[raw + 64..raw + 192].fill(0);
        p[raw + 128] = 0x40;
        push("B := (0, y1 = 0x40..00)", p, pv.to_vec(), VKEY);
        let mut p = proof.to_vec();
        p[raw + 128..raw + 192].fill(0);
        p[raw + 128] = 0x40;
        push("B := (x, y1 = 0x40..00, y0 = 0)", p, pv.to_vec(), VKEY);
    }
    // The 100-byte prefix and the program vkey.
    {
        let mut p = proof.to_vec();
        p[4..36].copy_from_slice(&one);
        push("exit_code := 1", p, pv.to_vec(), VKEY);
        let mut p = proof.to_vec();
        p[0] ^= 1;
        push("groth16 vk hash prefix, 1 bit flipped", p, pv.to_vec(), VKEY);
        push("proof = 99 bytes", proof[..99].to_vec(), pv.to_vec(), VKEY);
        push("proof = 100 bytes (no points)", proof[..100].to_vec(), pv.to_vec(), VKEY);
        push("proof empty", vec![], pv.to_vec(), VKEY);
        let wrong: &'static str = Box::leak(format!("{}1", &VKEY[..65]).into_boxed_str());
        push("vkey wrong (last digit)", proof.to_vec(), pv.to_vec(), wrong);
    }

    println!("\n== structured cases ({})", cases.len());
    let mut mismatches = 0;
    let mut guarded_mismatches = 0;
    for (name, p, v, k) in &cases {
        let s = sub_verify(p, v, k);
        let a = ark_verify(p, v, k, &pvk);
        let g = ark_verify_guarded(p, v, k, &pvk);
        if s != a {
            mismatches += 1;
        }
        if s != g {
            guarded_mismatches += 1;
        }
        println!("{:<44} sp1/substrate={:<5} ark={:<5} {:<8} ark+guard={:<5} {}", name, s, a, if s == a { "same" } else { "MISMATCH" }, g, if s == g { "same" } else { "MISMATCH" });
    }
    println!("structured: ark mismatches {mismatches}, ark+guard mismatches {guarded_mismatches}");

    // Every single-bit flip of the proof (and, with "exhaustive-pv", of the public values).
    let mode = std::env::args().nth(3).unwrap_or_default();
    if mode.starts_with("exhaustive") {
        let total = proof.len() * 8 + if mode == "exhaustive-pv" { pv.len() * 8 } else { 0 };
        println!("\n== exhaustive single-bit flips ({total})");
        let next = AtomicUsize::new(0);
        let acc = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
        let out = Mutex::new(Vec::new());
        let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
        std::thread::scope(|scope| {
            for _ in 0..threads {
                let (next, acc, out, pvk) = (&next, &acc, &out, &pvk);
                scope.spawn(move || loop {
                    let i = next.fetch_add(1, Ordering::Relaxed);
                    if i >= total {
                        break;
                    }
                    let mut p = proof.to_vec();
                    let mut v = pv.to_vec();
                    if i < proof.len() * 8 { p[i / 8] ^= 0x80 >> (i % 8) } else { let j = i - proof.len() * 8; v[j / 8] ^= 0x80 >> (j % 8) }
                    let s = sub_verify(&p, &v, VKEY);
                    let a = ark_verify(&p, &v, VKEY, pvk);
                    let g = ark_verify_guarded(&p, &v, VKEY, pvk);
                    for (k, b) in [s, a, g].into_iter().enumerate() { if b { acc[k].fetch_add(1, Ordering::Relaxed); } }
                    if s != a || s != g {
                        out.lock().unwrap().push((i, s, a, g));
                    }
                });
            }
        });
        let mut out = out.into_inner().unwrap();
        out.sort();
        println!("accepted: sp1/substrate {}, ark {}, ark+guard {}", acc[0].load(Ordering::Relaxed), acc[1].load(Ordering::Relaxed), acc[2].load(Ordering::Relaxed));
        let ark_mm = out.iter().filter(|d| d.1 != d.2).count();
        let guard_mm = out.iter().filter(|d| d.1 != d.3).count();
        for d in &out {
            let (byte, bit) = (d.0 / 8, 7 - d.0 % 8);
            println!("  flip {} byte {} bit {}: sp1/substrate={} ark={} ark+guard={}", if d.0 < proof.len() * 8 { "proof" } else { "pv" }, if d.0 < proof.len() * 8 { byte } else { byte - proof.len() }, bit, d.1, d.2, d.3);
        }
        println!("exhaustive: ark mismatches {ark_mm}, ark+guard mismatches {guard_mm}");
    }

    // Random corruptions, spread across threads.
    println!("\n== random corruptions ({random_cases}, 1-3 bit flips each)");
    let next = AtomicUsize::new(0);
    let accepted_sub = AtomicUsize::new(0);
    let accepted_ark = AtomicUsize::new(0);
    let unchanged = AtomicUsize::new(0);
    let guard_diffs = AtomicUsize::new(0);
    let diffs = Mutex::new(Vec::new());
    let regions = Mutex::new([0usize; 3]);
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    std::thread::scope(|scope| {
        for _ in 0..threads {
            let (next, accepted_sub, accepted_ark, diffs, regions, pvk, unchanged, guard_diffs) = (&next, &accepted_sub, &accepted_ark, &diffs, &regions, &pvk, &unchanged, &guard_diffs);
            scope.spawn(move || {
                loop {
                    let i = next.fetch_add(1, Ordering::Relaxed);
                    if i >= random_cases {
                        break;
                    }
                    // Seeded by case number, so every rerun tests the same inputs.
                    let mut rng = Rng(0x9E3779B97F4A7C15 ^ (i as u64 + 1).wrapping_mul(0xD1B54A32D192ED03));
                    let mut p = proof.to_vec();
                    let mut v = pv.to_vec();
                    let region = match rng.below(10) { 0 => 0, 1..=6 => 1, _ => 2 };
                    regions.lock().unwrap()[region] += 1;
                    for _ in 0..1 + rng.below(3) {
                        let bit = 1u8 << rng.below(8);
                        match region {
                            0 => { let j = rng.below(100); p[j] ^= bit }
                            1 => { let j = 100 + rng.below(256); p[j] ^= bit }
                            _ => { let j = rng.below(v.len()); v[j] ^= bit }
                        }
                    }
                    if p == proof && v == pv { unchanged.fetch_add(1, Ordering::Relaxed); }
                    let s = sub_verify(&p, &v, VKEY);
                    let a = ark_verify(&p, &v, VKEY, pvk);
                    if s != ark_verify_guarded(&p, &v, VKEY, pvk) { guard_diffs.fetch_add(1, Ordering::Relaxed); }
                    if s { accepted_sub.fetch_add(1, Ordering::Relaxed); }
                    if a { accepted_ark.fetch_add(1, Ordering::Relaxed); }
                    if s != a {
                        diffs.lock().unwrap().push((i, region, hex::encode(&p), hex::encode(&v), s, a));
                    }
                }
            });
        }
    });
    let mut diffs = diffs.into_inner().unwrap();
    diffs.sort();
    let regions = regions.into_inner().unwrap();
    println!("regions hit: prefix (vk hash, exit code, vk root, nonce) {}, Groth16 proof points {}, public values {}", regions[0], regions[1], regions[2]);
    println!("accepted: sp1/substrate {}, ark {}", accepted_sub.load(Ordering::Relaxed), accepted_ark.load(Ordering::Relaxed));
    println!("inputs left unchanged (two flips of the same bit cancel): {}", unchanged.load(Ordering::Relaxed));
    println!("mismatches: ark {}, ark+guard {}", diffs.len(), guard_diffs.load(Ordering::Relaxed));
    for d in diffs.iter().take(5) {
        println!("  case {} region {} sub={} ark={}\n    proof {}\n    pv {}", d.0, d.1, d.4, d.5, d.2, d.3);
    }
    println!("\nRESULT structured_mismatches={mismatches} structured_guarded_mismatches={guarded_mismatches} random_mismatches={} random_guarded_mismatches={}", diffs.len(), guard_diffs.load(Ordering::Relaxed));
}

/// Do substrate-bn's loader and the arkworks loader read the same verifying-key points?
/// This compares every point directly, including the ones an accepting case with
/// exit code 0 and nonce 0 never multiplies by a nonzero scalar.
pub fn vk_check() {
    use sp1_verifier::converter::{
        g1_point_to_uncompressed_bytes, g2_point_to_uncompressed_bytes,
        unchecked_compressed_x_to_g1_point, unchecked_compressed_x_to_g2_point,
    };
    let b: &[u8] = &GROTH16_VK_BYTES;
    let vk = load_ark_groth16_verifying_key_from_bytes(b).unwrap();
    let mut same = true;
    let mut g1 = |name: String, off: usize, ark: &G1Affine| {
        let sub = g1_point_to_uncompressed_bytes(&unchecked_compressed_x_to_g1_point(&b[off..off + 32]).unwrap()).unwrap();
        let eq = sub == g1_bytes(ark);
        same &= eq;
        println!("{name:<8} on curve {} same as substrate {eq}", ark.is_on_curve());
    };
    g1("alpha".into(), 0, &vk.alpha_g1);
    let num_k = u32::from_be_bytes(b[288..292].try_into().unwrap()) as usize;
    for i in 0..num_k {
        g1(format!("K[{i}]"), 292 + 32 * i, &vk.gamma_abc_g1[i]);
    }
    for (name, off, ark) in [("beta", 64usize, &vk.beta_g2), ("gamma", 128, &vk.gamma_g2), ("delta", 224, &vk.delta_g2)] {
        let sub = g2_point_to_uncompressed_bytes(&unchecked_compressed_x_to_g2_point(&b[off..off + 64]).unwrap()).unwrap();
        let eq = sub == g2_bytes(ark);
        same &= eq;
        println!("{name:<8} on curve {} in subgroup {} same as substrate {eq}", ark.is_on_curve(), ark.is_in_correct_subgroup_assuming_on_curve());
    }
    println!("K points {num_k}; RESULT vk_points_identical={same}");
}
