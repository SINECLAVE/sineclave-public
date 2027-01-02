//! Known-answer tests: the official NIST (ACVP) test vectors for ML-KEM-768, ML-DSA-44 and ML-DSA-65, run on the
//! public libraries this tool measures. The vector files are NIST's own, unmodified; README.md says how to get them.
//! This checks that the libraries compute what FIPS 203 and FIPS 204 prescribe. It is not a NIST validation.
use serde_json::Value;

/// The five NIST files and the SHA-256 of the versions this tool was tested with.
const DATOTEKE: [(&str, &str); 5] = [
    ("ML-KEM-keyGen-FIPS203", "1708c2d54d17a53577cd56694c002ef7a6687baaf05d567a077fee770a56d713"),
    ("ML-KEM-encapDecap-FIPS203", "42d4cf0816c9998fd43259ffd28773944be096a94dff2140346fa3f6de75f055"),
    ("ML-DSA-keyGen-FIPS204", "d4f2771fcb883f8cb77503b6e10416b0e2d4f7c20f5cd4998fa387a3b8ac9c8c"),
    ("ML-DSA-sigGen-FIPS204", "ba88872cab864233a00a440bd8702fc6592ab28c46f556d608c82e36a6b0d3b6"),
    ("ML-DSA-sigVer-FIPS204", "4854f7925098fab1a5d934ad9d18c7173588257fded326749977630d5fe9173a"),
];

fn hex(v: &Value, polje: &str) -> Vec<u8> {
    let s = v[polje].as_str().unwrap_or_else(|| panic!("the vector has no field {polje}"));
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).expect("hexadecimal")).collect()
}
fn hex_n<const N: usize>(v: &Value, polje: &str) -> [u8; N] { hex(v, polje).try_into().expect("length") }

#[derive(Default)]
struct Zbroj { ukupno: usize, dobro: usize }
impl Zbroj {
    fn red(&mut self, ime: &str, rezultati: Vec<bool>) {
        let (n, d) = (rezultati.len(), rezultati.iter().filter(|x| **x).count());
        println!("  [{}] {:<58} {:>3} / {}", if n == d && n > 0 { "OK  " } else { "FAIL" }, ime, d, n);
        self.ukupno += n.max(1); self.dobro += d;
    }
}

/// Every test of every group that fits.
fn testovi<'a>(j: &'a Value, uvjeti: &[(&str, &str)]) -> Vec<&'a Value> {
    j["testGroups"].as_array().expect("testGroups").iter()
        .filter(|g| uvjeti.iter().all(|(k, v)| g[*k].as_str() == Some(*v)))
        .flat_map(|g| g["tests"].as_array().expect("tests")).collect()
}

fn ml_kem(z: &mut Zbroj, kg: &Value, ed: &Value) {
    use aws_lc_rs::kem;
    use fips203::ml_kem_768::{CipherText, DecapsKey, EncapsKey, KG};
    use fips203::traits::{Decaps, Encaps, KeyGen, SerDes};
    const P: (&str, &str) = ("parameterSet", "ML-KEM-768");
    let f = |x: &str| testovi(ed, &[P, ("function", x)]);
    let aws_dk = |t: &Value| kem::DecapsulationKey::new(&kem::ML_KEM_768, &hex(t, "dk"));

    z.red("ML-KEM-768 key generation (fips203)", testovi(kg, &[P]).iter().map(|t| {
        let (ek, dk) = KG::keygen_from_seed(hex_n(t, "d"), hex_n(t, "z"));
        ek.into_bytes().to_vec() == hex(t, "ek") && dk.into_bytes().to_vec() == hex(t, "dk")
    }).collect());
    z.red("ML-KEM-768 encapsulation (fips203)", f("encapsulation").iter().map(|t| {
        let (k, c) = EncapsKey::try_from_bytes(hex_n(t, "ek")).unwrap().encaps_from_seed(&hex_n(t, "m"));
        k.into_bytes().to_vec() == hex(t, "k") && c.into_bytes().to_vec() == hex(t, "c")
    }).collect());
    // "encapsulation" vectors opened again, and "decapsulation" vectors, among them altered ciphertexts
    let otvori: Vec<&Value> = f("encapsulation").into_iter().chain(f("decapsulation")).collect();
    z.red("ML-KEM-768 decapsulation, altered ones included (fips203)", otvori.iter().map(|t| {
        let k = DecapsKey::try_from_bytes(hex_n(t, "dk")).unwrap().try_decaps(&CipherText::try_from_bytes(hex_n(t, "c")).unwrap());
        k.unwrap().into_bytes().to_vec() == hex(t, "k")
    }).collect());
    z.red("ML-KEM-768 decapsulation, altered ones included (AWS-LC)", otvori.iter().map(|t| {
        let c = hex(t, "c");
        aws_dk(t).unwrap().decapsulate(c.as_slice().into()).unwrap().as_ref() == hex(t, "k")
    }).collect());
    z.red("ML-KEM-768 malformed public keys refused (fips203)", f("encapsulationKeyCheck").iter().map(|t| {
        let b = hex(t, "ek");
        let prima = <[u8; 1184]>::try_from(b).ok().is_some_and(|b| EncapsKey::try_from_bytes(b).is_ok());
        prima == t["testPassed"].as_bool().unwrap()
    }).collect());
    z.red("ML-KEM-768 malformed public keys refused (AWS-LC)", f("encapsulationKeyCheck").iter().map(|t| {
        let prima = kem::EncapsulationKey::new(&kem::ML_KEM_768, &hex(t, "ek")).is_ok_and(|k| k.encapsulate().is_ok());
        prima == t["testPassed"].as_bool().unwrap()
    }).collect());
}

macro_rules! ml_dsa {
    ($z:expr, $kg:expr, $sg:expr, $sv:expr, $m:ident, $naziv:literal, $ver:ident, $pot:ident) => {{
        use aws_lc_rs::signature::{KeyPair, PqdsaKeyPair, UnparsedPublicKey, $pot, $ver};
        use fips204::$m::{self, PrivateKey, PublicKey};
        use fips204::traits::{KeyGen, SerDes, Signer, Verifier};
        const P: (&str, &str) = ("parameterSet", $naziv);
        // the interface applications use: the message itself is signed, with a context string
        const V: [(&str, &str); 3] = [P, ("signatureInterface", "external"), ("preHash", "pure")];
        let gen = testovi($kg, &[P]);
        $z.red(concat!($naziv, " key generation (fips204)"), gen.iter().map(|t| {
            let (pk, sk) = $m::KG::keygen_from_seed(&hex_n(t, "seed"));
            pk.into_bytes().to_vec() == hex(t, "pk") && sk.into_bytes().to_vec() == hex(t, "sk")
        }).collect());
        $z.red(concat!($naziv, " key generation (AWS-LC)"), gen.iter().map(|t| {
            PqdsaKeyPair::from_seed(&$pot, &hex(t, "seed")).unwrap().public_key().as_ref() == hex(t, "pk")
        }).collect());
        $z.red(concat!($naziv, " signing (fips204)"), testovi($sg, &V).iter().map(|t| {
            let rnd = if t["rnd"].is_string() { hex_n(t, "rnd") } else { [0u8; 32] };     // absent: deterministic
            let sk = PrivateKey::try_from_bytes(hex_n(t, "sk")).unwrap();
            sk.try_sign_with_seed(&rnd, &hex(t, "message"), &hex(t, "context")).unwrap().to_vec() == hex(t, "signature")
        }).collect());
        $z.red(concat!($naziv, " verification, forged ones refused (fips204)"), testovi($sv, &V).iter().map(|t| {
            let pk = PublicKey::try_from_bytes(hex_n(t, "pk")).unwrap();
            pk.verify(&hex(t, "message"), &hex_n(t, "signature"), &hex(t, "context")) == t["testPassed"].as_bool().unwrap()
        }).collect());
        // The two libraries were written independently: what one signs, the other must accept.
        $z.red(concat!($naziv, " each library accepts the other's signature"), gen.iter().map(|t| {
            let (pk, sk) = $m::KG::keygen_from_seed(&hex_n(t, "seed"));
            let kp = PqdsaKeyPair::from_seed(&$pot, &hex(t, "seed")).unwrap();
            let p = hex(t, "pk");
            let mut nj = vec![0u8; $m::SIG_LEN];
            let n = kp.sign(&p, &mut nj).unwrap();
            let nas = sk.try_sign(&p, b"").unwrap();
            let mut kriv = nas; kriv[7] ^= 1;
            let prima = |s: &[u8]| UnparsedPublicKey::new(&$ver, kp.public_key().as_ref()).verify(&p, s).is_ok();
            n == $m::SIG_LEN && pk.verify(&p, &nj.try_into().unwrap(), b"") && prima(&nas) && !prima(&kriv)
        }).collect());
    }};
}

/// Runs everything; true if every test passed.
pub fn provjeri(mapa: &str) -> bool {
    println!("NIST ACVP test vectors from {mapa}\n");
    let mut j = Vec::new();
    for (ime, otisak) in DATOTEKE {
        let put = std::path::Path::new(mapa).join(format!("{ime}.json"));
        let b = match std::fs::read(&put) {
            Ok(b) => b,
            Err(e) => { eprintln!("error: cannot read {}: {e}\nREADME.md says how to get the files from NIST.", put.display()); return false; }
        };
        let o: String = aws_lc_rs::digest::digest(&aws_lc_rs::digest::SHA256, &b).as_ref().iter().map(|x| format!("{x:02x}")).collect();
        println!("  {ime}.json: {}", if o == otisak { "the version named in README.md" } else { "another version than the one named in README.md" });
        match serde_json::from_slice::<Value>(&b) {
            Ok(v) => j.push(v),
            Err(e) => { eprintln!("error: {} is not a vector file: {e}", put.display()); return false; }
        }
    }
    println!();
    let mut z = Zbroj::default();
    ml_kem(&mut z, &j[0], &j[1]);
    ml_dsa!(z, &j[2], &j[3], &j[4], ml_dsa_44, "ML-DSA-44", ML_DSA_44, ML_DSA_44_SIGNING);
    ml_dsa!(z, &j[2], &j[3], &j[4], ml_dsa_65, "ML-DSA-65", ML_DSA_65, ML_DSA_65_SIGNING);
    println!("\n{} of {} tests passed", z.dobro, z.ukupno);
    z.dobro == z.ukupno
}
