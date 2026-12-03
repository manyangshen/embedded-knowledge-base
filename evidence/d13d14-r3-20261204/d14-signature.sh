#!/usr/bin/env bash
set -euo pipefail
umask 077
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

openssl version
set -x
for signer in release other; do
    openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$signer.key"
    openssl pkey -in "$signer.key" -pubout -out "$signer.pub"
done

# Fixed synthetic format: a one-digit counter followed by a payload line, both signed.
for counter in 1 2 3; do
    printf 'security-counter=%s\npayload=round3\n' "$counter" > "image-$counter.bin"
    openssl dgst -sha256 -sign release.key -out "image-$counter.sig" "image-$counter.bin"
done
printf 'security-counter=2\npayload=round4\n' > changed-payload.bin
printf 'security-counter=4\npayload=round3\n' > changed-counter.bin
openssl dgst -sha256 -sign other.key -out other.sig image-2.bin
sha256sum image-{1,2,3}.bin changed-{payload,counter}.bin release.pub other.pub
set +x

verify_signature() {
    printf '$ openssl dgst -sha256 -verify release.pub -signature %s %s\n' "$2" "$1"
    openssl dgst -sha256 -verify release.pub -signature "$2" "$1"
}

verify_image() {
    local field counter
    if ! verify_signature "$1" "$2"; then
        printf 'REJECT signature\n'
        return 10
    fi
    # The fixed minimum stands in for trusted device state in this host fixture.
    local minimum=2
    IFS='=' read -r field counter < "$1" || return 12
    [[ $field == security-counter && $counter =~ ^[0-9]$ ]] || return 12
    if (( counter < minimum )); then
        printf 'REJECT rollback: counter=%s minimum=%s\n' "$counter" "$minimum"
        return 11
    fi
    printf 'ACCEPT: counter=%s minimum=%s\n' "$counter" "$minimum"
}

check_image() {
    local name=$1 expected=$2 actual=0
    printf '\n%s\n' "$name"
    verify_image "$3" "$4" || actual=$?
    printf 'gate exit=%s, expected=%s\n' "$actual" "$expected"
    test "$actual" -eq "$expected"
}

printf '\nSignature-only diagnostic on signed image with counter=1\n'
verify_signature image-1.bin image-1.sig
check_image signed-at-minimum 0 image-2.bin image-2.sig
check_image signed-above-minimum 0 image-3.bin image-3.sig
check_image signed-below-minimum 11 image-1.bin image-1.sig
check_image changed-payload 10 changed-payload.bin image-2.sig
check_image changed-counter 10 changed-counter.bin image-2.sig
check_image different-signer 10 image-2.bin other.sig
printf '\nImage gates: 6/6 matched\n'
