//! Times SP1 Groth16 verification of one Post Fiat NAV reserve proof two ways:
//! sp1-verifier (substrate-bn) as Post Fiat calls it, and arkworks behind the guard.
//! Subcommands: `vk` compares verifying-key points, `diff N [exhaustive|exhaustive-pv]`
//! runs the differential test with N random corruptions.
mod ark_conv;
mod diff;
use ark_conv::load_ark_groth16_verifying_key_from_bytes;
use ark_groth16::prepare_verifying_key;
use sp1_verifier::{Groth16Verifier, GROTH16_VK_BYTES};
use std::time::Instant;

fn read_hex(path: &str) -> Vec<u8> {
    let text = std::fs::read_to_string(path).unwrap();
    hex::decode(text.trim().trim_start_matches("0x")).unwrap()
}

fn time<F: FnMut() -> bool>(label: &str, n: u32, mut f: F) {
    for _ in 0..2 {
        f();
    }
    let mut ok = true;
    let start = Instant::now();
    for _ in 0..n {
        ok &= f();
    }
    let per = start.elapsed().as_secs_f64() * 1000.0 / n as f64;
    println!("{label:<56} {per:>9.3} ms/call  ok={ok}  (n={n})");
}

fn main() {
    let proof = read_hex("proof.hex");
    let pv = read_hex("pv.hex");
    println!("proof {} bytes, public values {} bytes", proof.len(), pv.len());
    match std::env::args().nth(1).as_deref() {
        Some("vk") => return diff::vk_check(),
        Some("diff") => {
            let n = std::env::args().nth(2).map(|s| s.parse().unwrap()).unwrap_or(4000);
            return diff::run(&proof, &pv, n);
        }
        _ => {}
    }
    let n: u32 = std::env::args().nth(1).map(|s| s.parse().unwrap()).unwrap_or(30);
    let vkey = diff::DEFAULT_VKEY;

    time("sp1-verifier Groth16Verifier::verify (Post Fiat's call)", n, || {
        Groth16Verifier::verify(&proof, &pv, vkey, &GROTH16_VK_BYTES).is_ok()
    });
    time("arkworks + guard, key loaded and prepared every call", n, || {
        let vk = load_ark_groth16_verifying_key_from_bytes(&GROTH16_VK_BYTES).unwrap();
        diff::ark_verify_guarded(&proof, &pv, vkey, &prepare_verifying_key(&vk))
    });
    let pvk = prepare_verifying_key(&load_ark_groth16_verifying_key_from_bytes(&GROTH16_VK_BYTES).unwrap());
    time("arkworks + guard, prepared key cached (as the patch does)", n * 10, || {
        diff::ark_verify_guarded(&proof, &pv, vkey, &pvk)
    });
    // One flipped bit in A.x must fail on both paths.
    let mut bad = proof.clone();
    bad[100 + 10] ^= 1;
    println!(
        "tampered proof (byte 110 bit 0): sp1-verifier ok={}, arkworks + guard ok={}",
        Groth16Verifier::verify(&bad, &pv, vkey, &GROTH16_VK_BYTES).is_ok(),
        diff::ark_verify_guarded(&bad, &pv, vkey, &pvk)
    );
}
