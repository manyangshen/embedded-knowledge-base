import shlex
import ssl
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


SERVICE = "gateway.example.test"
OTHER_NAME = "other.example.test"


def openssl(work, *args, expected=0):
    command = ("openssl", *args)
    print(f"$ {shlex.join(command)}", flush=True)
    result = subprocess.run(command, cwd=work, check=False)
    print(f"openssl exit={result.returncode}", flush=True)
    if result.returncode != expected:
        raise RuntimeError(f"expected exit={expected}")


def issue_certificates(work):
    key_options = ("-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-noenc")
    for ca in ("test-ca", "other-ca"):
        openssl(work, "req", "-x509", *key_options, "-sha256", "-days", "7",
                "-subj", f"/CN={ca}", "-keyout", f"{ca}.key", "-out", f"{ca}.pem",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")

    openssl(work, "req", *key_options, "-subj", "/CN=synthetic-server",
            "-keyout", "leaf.key", "-out", "leaf.csr")
    (work / "leaf.ext").write_text(
        "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
        f"extendedKeyUsage=serverAuth\nsubjectAltName=DNS:{SERVICE}\n",
        encoding="ascii",
    )
    openssl(work, "x509", "-req", "-in", "leaf.csr", "-CA", "test-ca.pem", "-CAkey",
            "test-ca.key", "-set_serial", "1", "-days", "2", "-sha256", "-extfile",
            "leaf.ext", "-out", "leaf.pem")
    openssl(work, "x509", "-in", "leaf.pem", "-noout", "-issuer", "-subject", "-dates",
            "-ext", "subjectAltName")


def tls13_handshake(server_context, client_context, name):
    client_in, client_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    server_in, server_out = ssl.MemoryBIO(), ssl.MemoryBIO()
    client = client_context.wrap_bio(client_in, client_out, server_hostname=name)
    server = server_context.wrap_bio(server_in, server_out, server_side=True)
    pending = {client, server}
    for _ in range(10):
        for peer, outgoing, incoming in ((client, client_out, server_in),
                                         (server, server_out, client_in)):
            if peer in pending:
                try:
                    peer.do_handshake()
                except ssl.SSLWantReadError:
                    pass
                else:
                    pending.remove(peer)
            if outgoing.pending:
                incoming.write(outgoing.read())
        if not pending:
            return client.version()
    raise RuntimeError("handshake did not finish")


def main():
    print(ssl.OPENSSL_VERSION, flush=True)
    with TemporaryDirectory(prefix="d13-tls-") as directory:
        work = Path(directory)
        issue_certificates(work)
        trust = ("-trusted", "test-ca.pem", "-purpose", "sslserver")
        print(f"Chain-only diagnostic against intended service {OTHER_NAME}:", flush=True)
        openssl(work, "verify", *trust, "leaf.pem")
        openssl(work, "verify", *trust, "-verify_hostname", SERVICE, "leaf.pem")
        openssl(work, "verify", *trust, "-verify_hostname", OTHER_NAME, "leaf.pem", expected=2)

        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.minimum_version = ssl.TLSVersion.TLSv1_3
        server.load_cert_chain(work / "leaf.pem", work / "leaf.key")
        cases = ((SERVICE, "test-ca.pem", None), (OTHER_NAME, "test-ca.pem", 62),
                 (SERVICE, "other-ca.pem", 20))
        for name, ca, expected_error in cases:
            client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            client.minimum_version = ssl.TLSVersion.TLSv1_3
            client.hostname_checks_common_name = False
            client.load_verify_locations(cafile=work / ca)
            print(f"TLS handshake: expected_name={name}, ca={ca}", flush=True)
            try:
                version = tls13_handshake(server, client, name)
            except ssl.SSLCertVerificationError as error:
                print(f"verify_code={error.verify_code}: {error.verify_message}", flush=True)
                if error.verify_code != expected_error:
                    raise
            else:
                print(f"handshake completed: {version}", flush=True)
                if version != "TLSv1.3" or expected_error is not None:
                    raise RuntimeError("unexpected handshake result")
        print("TLS handshakes: 3/3 matched")


if __name__ == "__main__":
    main()
