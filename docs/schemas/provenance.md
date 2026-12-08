# Provenance and Signing

mzPeak includes an *optional* common mechanism for verifying the provenance of an archive using public key cryptography.
A writer [MAY]{class="may-chip"} produce SHA-512 digests of member files, as the [Digest Process](#digest-process) defines them, and sign them with a private key
controlled by the source instrument or other authorized data producer. The signed digest is then stored along
with the associated public key in [Cryptographic Message Syntax (CMS)](https://datatracker.ietf.org/doc/html/rfc5652/) as
[Distinguished Encoding Rules (DER)](https://en.wikipedia.org/wiki/X.690#DER_encoding) binary, described below.
The key pair used [MUST]{class="must-chip"} be any of the following cipher + encoding pairs, which will be described
in the CMS payload. Every file in the archive *except* the `provenance.parquet` and `mzpeak_index.json`  [MUST]{class="must-chip"} be
signed in order for the complete mzPeak archive to be verified.

??? info "Cryptographic standards and Object Identifiers (OIDs)"
    Most named entities in cryptographic standards use an Object Identifier (OID) to uniquely identify that
    entity independent of its commonly used name. OIDs take the form of a sequence of digits separated by `.`
    to denote partition namespaces.


## Accepted Signatures

- Ed448 (signature OID `1.3.101.113`) of the SHA-512 digest (digest OID `2.16.840.1.101.3.4.2.3`) of the data.
- ECDSA of the SHA-512 digest of the data (signature OID `1.2.840.10045.4.3.4`). A verifier [SHOULD]{class="should-chip"}
  support the following curves:
    - P-384
    - P-521
  with additional curves disallowed.
- ML-DSA of the SHA-512 digest of the data. A verifier [SHOULD]{class="should-chip"} support the following variants:
    - ML-DSA 44 (signature OID `2.16.840.1.101.3.4.3.17`)
    - ML-DSA 65 (signature OID `2.16.840.1.101.3.4.3.18`)
    - ML-DSA 87 (signature OID `2.16.840.1.101.3.4.3.19`)

Unlike in the [index file](../archive/index-file.md), when a SHA digest is mentioned, the *raw bytes* of the digest are used,
not the hexadecimal text encoding. Additionally, while SHA-256 is much more common in cryptography, the cryptographic standards
do [NOT]{class="not-chip"} consistently distinguish between the hash used to digest the message and the hash used to prepare the signed attributes
for signing ([RFC 5652 section 5.4](https://www.rfc-editor.org/info/rfc5652/#section-5.4)). For simplicity, it is better to be
consistent everywhere.

## Chain of Trust

CMS defines a certificate verification chain whereby someone can verify that the instrument's private key was used to
generate a signature using the encoded public key, and then verify that the public key is tied to that instrument. If
a public key validates a signature, it can be checked that the certificate was issued by another entity by comparing
the signatures in the issued certificate against the issuing certificate's public key. This process is repeated until
we reach the end of the chain, a "root" of trust, who is and [MUST]{class="must-chip"} be trusted implicitly.

Either a vendor-specific or community managed body [MAY]{class="may-chip"} provide the roots of trust certificates for these chains,
acting as a certificate authority (CA) and certificate revocation list (CRL) issuer. A verifier that checks signatures
[MUST]{class="must-chip"} obtain its root certificates and CRLs from a trusted source.

### Certificate Permissions

Instrument signing roots of trust convey different meaning to signature verification than a root of trust that is
responsible for authenticating user identities. Instrument signing keys [MUST]{class="must-chip"} carry an extended key usage (EKU)
attribute (an OID to be registered), and verifiers [MUST]{class="must-chip"} check that this key has signed all files to claim
this file is valid and represents the original data. Instrument signing key issuer roots of trust [MUST]{class="must-chip"} carry both
the EKU (an OID to be registered) and may carry additional policy constraints per [RFC 5280](https://www.rfc-editor.org/info/rfc5280).
Other roots of trust with different intents are beyond the scope of this specification.

mzPeak archive verifying software [MUST]{class="must-chip"} report which members are verified by which roots of trust.

## Signature Table Schema

The signature table has the following layout

- **`index`** (uint64): the index, which [MUST]{class="must-chip"} equal the row's 0-based position in the table, counting rows in the order in which they are stored. Primary key for the `provenance` table.
- **`filename`** (string): the name of the file entry this signature came from or the special token `"*"` denoting a glob node, see below [Glob Nodes](#glob-nodes). File names that involve path traversal via `..` [MUST]{class="must-chip"} be rejected.
- **`row_group`** (uint64, optional): for Parquet files, the row group index that a particular column chunk belongs to.
- **`column`** (uint64, optional): for Parquet files, the column index that a particular column chunk belongs to.
- **`path`** (string, optional): for Parquet files, the dotted path in the Parquet schema for this column.
- **`offset`** (uint64, optional): for Parquet files, the offset into the raw byte stream this column begins at. When `null`, the offset is 0.
- **`length`** (uint64, optional): for Parquet files, the number of bytes to read. When `null`, the length is the length of the entire file.
- **`signature`** (binary): the SHA-512 digest that the [Digest Process](#digest-process) computes for this row, signed in CMS DER.

When signing an archive member file, the entire file [MUST]{class="must-chip"} be signed first, and only then [MAY]{class="may-chip"}
segments be signed, and all segments [MUST]{class=must-chip} have a larger index than the whole file they come from. A signature on the entire file
determines it is valid. Signing the segments is only performed if the writer wants to be able to explain which part of the file was
invalidated.

When signing a Parquet column chunk, or checking a row's `offset` and `length`, consult the Parquet column chunk metadata. This is read from the file footer
and the ER diagram showing where these are found is available at <https://parquet.apache.org/docs/file-format/metadata/>.

- `offset` is `dictionary_page_offset` if present, `data_page_offset` otherwise.
- `length` is `total_compressed_size` of the column chunk.
- `row_group` is the index of the source row group in the Parquet file.
- `column` is the index in the column list for this column in the Parquet schema.
- `path` is the `name` in the Parquet schema, the dotted path from the root of the schema.

For Parquet file entries `row_group` and `column` indices are sufficient to retrieve the `path`, `offset`, and `length` metadata from a
well-formed Parquet file. The `offset` and `length` fields of the signature table [SHOULD NOT]{class="should-chip"} be trusted.

While whole-file signatures (`offset` and `length` are `null`) alone are sufficient to detect if the content has been changed, they do not tell the
reader what has changed, and data corruption is indistinguishable from tampering when the data are still technically
readable. By signing segments of the file, it is possible to determine where the changes were made and potentially
retain trust in parts of the file.

The final row in the table [MUST]{class="must-chip"} be a glob node. There [MAY]{class="may-chip"} be multiple glob nodes, but the final glob node [MUST]{class="must-chip"} be the
most recent. The order of entries in the table [MUST NOT]{class="must-not-chip"} change when an mzPeak archive is rewritten, even if none of the data
changed.

### Digest Process

When digesting a file, a file segment, or a glob node for signing *or* verification, the following steps [MUST]{class="must-chip"} be followed to produce a valid digest
that is more difficult for an attacker to defeat. When operating on uncompressed ZIP archives, as always, file
offsets are relative to the ZIP member. The steps use the row's own `index`, `filename`, `offset`, and `length` values, except that step 2
hashes a fixed value in place of a glob node's `index`. An `offset` or `length` that is `null` stays `null`, whatever default the
[Signature Table Schema](#signature-table-schema) gives for it, and no value is taken from a Parquet footer instead.

1. Initialize SHA-512 digest hash. All hashing operations are with respect to this hash. Hash the 27 ASCII bytes of
   `mzPeak provenance digest v1`, then the byte 0x00.
2. Hash the `index` as a little endian (LE) uint64. For a glob node, hash the value 0xFFFFFFFFFFFFFFFF as a LE uint64 in place
   of the `index`.
3. Open the byte stream for `filename` in the archive or, for a glob node, the byte stream defined under [Glob Nodes](#glob-nodes).
4. Take the UTF-8 bytes of the row's `filename` value exactly, without Unicode normalization or re-encoding. Hash the number of
   bytes as a LE uint64, then the bytes. A `filename` that is not valid UTF-8 is a failure.
5. If `offset` is `null`, hash the byte 0x00. Otherwise hash the byte 0x01 and `offset` as a LE uint64, and seek the byte stream to `offset`.
6. If `length` is `null`, hash the byte 0x00. Otherwise hash the byte 0x01 and `length` as a LE uint64. Read the byte stream in batches, hashing each batch until
   `length` bytes have been read *or* until EOF if `length` is `null`. Failure to read the `length` bytes when specified is a failure.
   Any error during reading is also a failure and [SHOULD]{class="should-chip"} be reported.
7. Finalize the hash to produce the digest.

??? example "Digest test vectors"
    The vectors fix the bytes hashed and nothing else. Hex bytes are shown with spaces added for readability. A member
    `café.bin`, which is not a Parquet file, holds the ten bytes 0x00 to 0x09. Its name is 8 characters but 9 bytes in UTF-8.
    In every row below, `row_group`, `column`, and `path` are `null`. A whole-file row for it with `index` 0 hashes
    `6d7a5065616b2070726f76656e616e636520646967657374207631 00 0000000000000000 0900000000000000 636166c3a92e62696e 00 00 00010203040506070809`
    and has the digest
    `fcd1872be097664b03812c1ef11eb2c97ec1f9f7a50eb08c76fc5e7402321a145fd88041acd817ad6d019285e0169fab814c140f3ae87263682452db6310e86c`.
    A segment row for it with `index` 1, `offset` 0, and `length` 4 hashes the `offset` because it is not `null`, although it is 0:
    `6d7a5065616b2070726f76656e616e636520646967657374207631 00 0100000000000000 0900000000000000 636166c3a92e62696e 01 0000000000000000 01 0400000000000000 00010203`
    and has the digest
    `e4b6eea64a41e7fbdbd018398a4671b390d2f146279c2f1cd010aaf06fee0ae713dd18261e5041057e65cc58a0b99fc3eaeea632bfd8dd14473ec99a699594d7`.
    A glob node with `index` 2 after two rows whose `signature` values are the stand-ins 0xAA 0xBB and
    0xCC 0xDD 0xEE hashes, with 0xFFFFFFFFFFFFFFFF in place of its `index`,
    `6d7a5065616b2070726f76656e616e636520646967657374207631 00 ffffffffffffffff 0100000000000000 2a 00 00 0200000000000000 aabb 0300000000000000 ccddee`
    and has the digest
    `ed6991c9c64fa67baaf870738a4a59eb391edfc33ff5c9dfac85ea8e7c9f327549cf1136de5cfdf4953f12c095320d0f51bb3d5e9fe762c134cb74ac1a2d0ddc`.

### Glob Nodes

When `filename` is `"*"`, the byte stream of step 3 of the [Digest Process](#digest-process) is the concatenation, in ascending order of
`index`, of the `signature` values of all rows of the `provenance` table whose `index` is less than the index of this row, earlier glob
nodes included. Each value is preceded by its length in bytes as a LE uint64 and is used as stored, not re-encoded. A `signature`
value among them that is `null` is a failure. The stream holds nothing else. The resulting digest is the glob digest of the
[Signing Process](#signing-process).

A glob node [MUST]{class="must-chip"} have `row_group`, `column`, `path`, `offset`, and `length` all `null`.

Because a glob node has `offset` and `length` `null`, every glob node hashes the same bytes before its stream, and the stream of a
glob node extends the stream of every earlier glob node. The digests of all glob nodes of a table can therefore be computed in one
pass with one running hash: hash those leading bytes once, add each row's length-prefixed `signature` value in ascending order of
`index`, and finalize a copy of the hash at each glob node before adding that node's own value. Such a forward pass can run before
the walk of the [Verification Process](#verification-process) and does not change the order in which rows are verified.

## Signing Process

When signing an mzPeak file, the following steps are performed for each signature row, using the glob digest for glob rows:

1. A SHA-512 digest of the file is produced according to the [Digest Process](#digest-process) shown above stored as `digest`.
2. A `SignedAttributes`, a list of attributes, stored as `signedAttrs` is constructed containing the following entries in DER encoding order:
      - `attrType` = "content-type" (`1.2.840.113549.1.9.3`), `attrValues` = "data" (`1.2.840.113549.1.7.1`)
      - `attrType` = "signing-time" (`1.2.840.113549.1.9.5`), `attrValues` = the current time in UTC, or generalized time after the year 2049
      - `attrType` = "message-digest" (`1.2.840.113549.1.9.4`), `attrValues` = `digest` computed above
   The writer [MAY]{class="may-chip"} additionally follow [RFC 5126 CAdES](https://www.rfc-editor.org/info/rfc5126/) guidelines and add additional signing attributes such as:
      - `attrType` = "commitment-type-indication" (`1.2.840.113549.1.9.16.2.16`), with any appropriate list of claims for values, but especially "proof-of-creation" (`1.2.840.113549.1.9.16.6.6`)
      - `attrType` = "signing-certificate-v2" (`1.2.840.113549.1.9.16.2.47`), with `attrValues` being defined by [RFC 5035](https://www.rfc-editor.org/info/rfc5035/), using SHA-512 as the hash algorithm.
      - `attrType` = "content-identifier" (`1.2.840.113549.1.9.16.2.7`), `attrValues` = an octet string formatted as described in [RFC 2634 section 2.7](https://www.rfc-editor.org/info/rfc2634/#page-21). This is required for signing derived data, [see below](#use-beyond-instrument-linkage).
3. The private key is loaded and used to sign the DER representation of `signedAttrs` to form a
   `signed_digest` value per [RFC 5652 section 5.4](https://www.rfc-editor.org/info/rfc5652/#section-5.4),
   and then clear the key from memory. A PKCS #11 implementation [MAY]{class="may-chip"} be used to perform the signing using
   dedicated hardware for the purpose, in which case the private key remains in secure storage.
   When using ECDSA, the DER encoding must again be SHA-512 hashed, but the EdDSA and ML-DSA methods use the
   "pure" form of signing, signing the DER encoding directly, not rehashing the signing attributes
   first.
4. The companion public key certificate for the private key is loaded. Its identifier, either as an
   [`IssuerAndSerialNumber`](https://datatracker.ietf.org/doc/html/rfc5652/#section-10.2.4) instance or as a
   [`SubjectKeyIdentifier`](https://datatracker.ietf.org/doc/html/rfc5280#section-4.2.1.2) instance stored as
   `signer_id`.
5. The writer [MAY]{class="may-chip"} acquire an [RFC 3161](https://datatracker.ietf.org/doc/html/rfc3161) timestamp token from
   a trusted timestamp authority (TSA) using a SHA-512 digest of the `signed_digest`'s octet string, excluding the DER
   tag and length as the message imprint of the timestamp request. The resulting timestamp token is used to write
   `UnsignedAttributes`, a list of attributes, stored as `unsignedAttrs` with the following entry:
      - `attrType` = "signature-time-stamp-token"(`1.2.840.113549.1.9.16.2.14`), `attrValues` = the timestamp token, itself a
        CMS `ContentInfo` structure signed by the TSA with content type `TSTInfo` (`1.2.840.113549.1.9.16.1.4`). A valid token
        establishes that the signature existed by the time authenticated by the TSA.
      - The writer [MAY]{class="may-chip"} additionally follow [RFC 5126 CAdES](https://www.rfc-editor.org/info/rfc5126/) guidelines
        and add more unsigned attributes such as:
         - `attrType` "revocation-values" (`1.2.840.113549.1.9.16.2.24`)
6. A [`SignerInfo`](https://datatracker.ietf.org/doc/html/rfc5652/#section-5.3) instance `signerInfo` is constructed
   with a version according to the signing certificate per the RFC, with signed attributes `signedAttrs`,
   signature `signed_digest`, signature algorithm and digest algorithm OIDs appropriate for the private key as
   [described above](#accepted-signatures). If `unsignedAttrs` is defined, it is stored in `signerInfo`. The
   signature algorithm parameters [MUST]{class="must-chip"} be absent. Writers also omit the parameters of the
   SHA-512 digest algorithm identifier per [RFC 5754 section 2](https://www.rfc-editor.org/rfc/rfc5754.html#section-2)
7. A [`SignedData`](https://datatracker.ietf.org/doc/html/rfc5652/#section-5.1) `signedData` is constructed with
   `version` defined per the RFC section, digest algorithms appropriate to the method used (SHA-512),
   encapsulated content info of type `data` (`1.2.840.113549.1.7.1`) and no content, and the signing certificate
   as well as any number of additional certificates required to link that certificate to a root of trust
   as the `certificates` set. The `signerInfo` value from step 6 is used as the `SignerInfos` member. Additional
   signers [MAY]{class="may-chip"} be included, repeating steps 3-6 for each additional signer. Any certificate revocation lists
   and expiration information available [MAY]{class="may-chip"} be included in the `signedData`'s `crls` field.
8. A [`ContentInfo`](https://datatracker.ietf.org/doc/html/rfc5652/#section-3) message is constructed with content type
   of "signed-data" (`1.2.840.113549.1.7.2`) and content of `signedData` is produced as the final CMS envelope
   content.

## Verification Process

When verifying an mzPeak file has not been tampered with or decayed, the following steps are performed for
each row in the signature table. Rows [MUST]{class="must-chip"} be processed in reverse order, walking in descending `index`
order. If a row refers to a file that is replaced by derived data later in the table, it may fail verification
because the file being hashed is no longer the file that was signed. If this failure occurs, check that the whole file was
not mentioned further down the table, thus encountered earlier in the iteration process to make this a non-failure.

1. Generate a SHA-512 digest according to the [Digest Process](#digest-process) described above.
2. Parse the CMS content in `signature` column of the row and confirm this is a signed-data message.
   The remaining operations are with respect to the CMS message and the recalculated digest.
3. Extract `signerInformation` from the CMS message and locate the issuing signer. The signer's `digestAlgorithm`
   [MUST]{class="must-chip"} be SHA-512 and the `signatureAlgorithm` [MUST]{class="must-chip"}
   be one of the supported signature algorithms listed [above](#accepted-signatures) and the signature algorithm parameters
   [MUST]{class="must-chip"} be absent or an empty DER SEQUENCE. For the SHA-512 digest identifier,
   algorithm parameters [MUST]{class="must-chip"} be absent or `NULL` per [RFC 5754 section 2](https://www.rfc-editor.org/rfc/rfc5754.html#section-2).
1. Find the `SignedData` certificate whose `sid` matches the issuer and serial number or subject key identifier of the issuing signer and
   extract the public key for that certificate. All other certificates in `SignedData` are treated as intermediate
   certificates needed to tie the issuing certificate to a root of trust, or are the issuing certificate for an additional signer.
2. Extract the bytes of the DER `signedAttributes` from issuing signer. Replace the leading `IMPLICIT` tag
   byte (0xA0) with the `SET` tag byte (0x31) per [RFC 5652 section 5.4](https://www.rfc-editor.org/info/rfc5652/#section-5.4).
   This will be used to verify that the signature hasn't been tampered with and was signed by the private key via
   the public key. If the signed attributes include a "content-identifier" (`1.2.840.113549.1.9.16.2.7`) attribute, check that
   it has been superseded by a row with a greater `index`, as described under [Derived Data](#derivative-data). Always check the
   original rwo's signature and signer authority.
3. Extract `signature` from issuing signer. Using the public key from the certificate to verify that the
   `signature` value matches the `signedAttributes` DER encoded bytes. As noted previously, ECDSA keys
   require that the `signedAttributes` DER be hashed with SHA-512, while the other keys work on the DER bytes
   directly.
4. From the `signedAttributes` structure just verified, extract the attribute with a `type` of "message-digest" (`1.2.840.113549.1.9.4`)
   and confirm it matches the recomputed SHA-512 digest bytes (not text) for this row. For an authenticated replacement whose original
   bytes are unavailable, report that digest comparison as unavailable.
8. Verify that the certificate which provided the signing public key and associated intermediate
   are valid according to the X.509 verification procedure described in [RFC 5280](https://www.rfc-editor.org/info/rfc5280/).
   If embedded certificate revocation information is provided, it [MAY]{class="may-chip"} be used if no appropriate information is
   available from a trusted CA. If an [RFC 3161](https://datatracker.ietf.org/doc/html/rfc3161) "signature-time-stamp-token" is
   present, it [SHOULD]{class="should-chip"} also be verified, and then that time used to determine if the signing key was valid
   at the verified token time. The `signing-time` attribute is a signer claim. An offline instrument [MAY]{class="may-chip"} sign before a gateway
   requests a token for the exporting signature.

If an archive contains a `provenance.parquet` table, a reader or verifier [MUST NOT]{class=must-chip} report the archive as signed or verified unless every row
that is not superseded passed verification and the signer's identity is established. Users [SHOULD NOT]{class=should-chip} treat the existence of the member itself
as an indicator of anything until verification is complete.

## Use Beyond Instrument Linkage

It may be tempting to add additional roles beyond instrument -> vendor verification. To avoid increasing the complexity
of the signing and verification process, writers [SHOULD NOT]{class="should-chip"} cryptographically sign non-raw datasets unless they can secure their private keys. In
practice, it is difficult for the average piece of software to secure its private keys when it is run on untrusted
hardware or distributed as source code.

Regulated software systems where such infrastructure can be put in place [MAY]{class="may-chip"} add more applications as defined below.
Each operation [MUST]{class="must-chip"} add a new row to the provenance table, and ensure that the table ends with a new glob node once
all new records are added. These environments [MUST]{class="must-chip"} also ensure that relevant infrastructure for timestamp tokens and other elements
of CAdES are available, much of which is beyond the scope of this specification.

### Registration/Approval

Another authority may add a [countersignature (RFC 5652 section 11.4)](https://www.rfc-editor.org/info/rfc5652/#section-11.4) to
indicate the approval or attestation. The most recent glob node is countersigned, which does not require rehashing or resigning.
These attestations [MUST]{class="must-chip"} be bound to an authenticated user identity.

### Derivative Data

If derived data needs to be attributable and traceable after replacing an existing archive member, writers [MAY]{class="may-chip"} add a signed
attribute "content-reference" (`1.2.840.113549.1.9.16.2.10`) whose value is a [`ContentReference (RFC 2634)`](https://www.rfc-editor.org/info/rfc2634/#section-2.11) referring to a previous version of the file being replaced. Someone who has access to the original file may then
check that it matches the claim made here. The correctness of the derivation process remains unverifiable. The existing row for this file
is [NOT]{class="not-chip"} removed from the provenance table. The verifier [SHOULD]{class="should-chip"} skip recomputing its digest only if the original bytes
are unavailable and a verified, authorized replacement binds the original row. Match the complete "content-reference", including
`originatorSignatureValue`, to the original signer and its "content-identifier" (`1.2.840.113549.1.9.16.2.7`). Report the original bytes as
unavailable. The presence of a "content-reference" [SHOULD]{class="should-chip"} disqualify a file as being considered the original data.

When derivative data adds a new file without replacing an existing file, there does not exist a previously signed file to refer to.
In this case, it [MUST]{class="must-chip"} refer to the last glob node in the table.

In either case, in addition to writing any additional rows to the provenance table, a new glob node [MUST]{class="must-chip"} be added.

### Authenticated History

This optional profile uses the signature table, digest procedure, and CMS algorithms above. A writer [MAY]{class="may-chip"} add an
authenticated history by including a signed stage statement on each glob. A verifier claims this profile only when it
checks the complete table under the following rules. A recipient that requires this profile [MUST NOT]{class="must-not-chip"} accept
verification of individual signature rows in its place.

#### Stages and signed member identity

A stage is one acquisition, vendor-attested conversion, or processing operation. Its glob covers the CMS bytes of
every earlier row as specified above. The stage statement additionally binds the interpretation of the rows
introduced since the preceding glob, or since the start of the table for the first stage. The SHA-512 digest of a
member alone does not identify the archive path at which it belongs.

Each primary `SignerInfo` in the glob [MUST]{class="must-chip"} carry exactly one copy of the same stage statement as a signed
attribute. The attribute OID is to be assigned. The proposed version 1 value is a DER SEQUENCE with fields in the
order below. Integer fields use nonnegative ASN.1 INTEGER values within the range of uint64. Text fields use
UTF8String, with exact, case-sensitive comparisons. SHA-512 digests use 64 raw bytes in an OCTET STRING.

|  Field |  Value |
|:-------|-------:|
| Version | INTEGER `1`. |
| Stage kind | ENUMERATED `acquisition(0)`, `processing(1)`, or `conversion(2)`. |
| Checkpoint index | This glob's `index`. |
| Member rows | Nonempty SEQUENCE of descriptors for all member rows introduced by this stage, in ascending table index order. |
| Signers | Nonempty SET OF pairs of the DER leaf certificate's SHA-512 digest and the CMS signature AlgorithmIdentifier. |
| Inputs | SEQUENCE of pairs of earlier stage glob index and its whole-member row index, sorted by both indices. |
| Software | `[0] EXPLICIT` SEQUENCE of software name, version, release artifact digest, and parameters digest, when present. |
| Vendor source | `[1] EXPLICIT` vendor conversion claim, present only for a conversion. |

Encode each pair and member descriptor as a DER SEQUENCE. Each member descriptor contains, in order, the row
index, exact archive-relative filename, uncompressed full member length, and the following values where present.
Each optional value is explicitly tagged to distinguish it from null. The tags are `[0]` row group, `[1]` column, `[2]`
column path, `[3]` offset, and `[4]` length. The encoding of each present value is the same integer or text type
specified above. A verifier [MUST]{class="must-chip"} compare the descriptor with the actual row, including the presence or absence
of optional values. Verify the signed full member length against the uncompressed stream when the bytes are
available.

#### Signer authority and algorithm policy

A verifier [MUST]{class="must-chip"} validate the primary signatures and require their exact certificate and algorithm set to match the
signed statement. Reject duplicate signer pairs and unsupported stage statement versions. The verifier [MUST]{class="must-chip"}
enforce the recipient's independently selected minimum algorithm policy. A recipient [MAY]{class="may-chip"} require both a
classical and an ML-DSA signature on each stage statement. Every included primary signature [MUST]{class="must-chip"} validate.
Countersignatures remain separate approval evidence and do not satisfy that requirement. A recipient [MAY]{class="may-chip"}
separately require an ML-DSA certificate path, including the trust anchor.

Verify the certificate path and revocation, then verify that the recipient authorizes the signer for the specific identity
and claim. The roles are instrument acquisition, vendor conversion, processing, software publisher, and archive
approval. The authorization policy [MUST]{class="must-chip"} come from an independent source. It can bind a leaf fingerprint to an
instrument or application identity, or use explicit issuer and certificate constraints selected by the recipient. A valid
chain on its own does not authorize a role. Embedded roots [MUST NOT]{class="must-not-chip"} define trust. Report signature validity,
path validity, authorization, and revocation separately. Absent revocation evidence [MUST NOT]{class="must-not-chip"} be reported as
good. An authenticated history requires valid certificate path, authorization, and revocation results for each
required signer. Signing leaves [MUST]{class="must-chip"} be non-CA certificates with `digitalSignature` key usage and without
`keyCertSign` . Withhold acceptance if a check required by the recipient remains unverified. Signing keys
[MUST NOT]{class="must-not-chip"} be distributed with an archive or software release.

#### Vendor-attested RAW conversion

A conversion claim records the vendor identity, RAW format, verification method, verifier name and version, result,
and original source inventory. It contains a SEQUENCE of these five text fields, an ENUMERATED result ( `passed(0)` ,
`failed(1)` , `unknown(2)` ), a SEQUENCE of source entries in lexicographic UTF-8 path order, and optionally a
`[0] EXPLICIT` integer giving the whole-member row index of a verification report introduced by this stage. Each source
entry is a DER SEQUENCE containing the exact relative filename, size, and SHA-512 of the complete source file. For
a single file use its basename. For a directory list every regular file under its relative path and exclude empty
directories. Reject duplicate paths, case aliases, links and special files. The source inventory is separate from
mzPeak archive coverage

The vendor [MUST]{class="must-chip"} verify, inventory, and convert the same stable source content. The recipient [MUST]{class="must-chip"}
independently authorize the vendor, format, method and verifier, and require a signed `passed` result for
acceptance. Report vendor attestation and independent matching of source bytes separately. When the recipient
supplies RAW files, reject missing, changed, unreadable, or extra files. When they are unavailable, report source
integrity as unknown and withhold acceptance if source bytes are required. This stage establishes a conversion
claim. An acquisition claim requires its own authorized instrument signature.

#### Software publisher approval

A publisher can sign an artifact once for reuse across archives. The signed content is a DER SEQUENCE of a fixed
UTF8String `mzPeak-software-release`, INTEGER `1`, software name, software version, SHA-512 of the exact
artifact, and the same exact signer-set field as a stage statement. Use an independent CMS SignedData object with
that statement as its attached id-data content and the signature algorithms above. To carry the proof in the same
Parquet table, include it as a CMS unsigned attribute of a glob SignerInfo (attribute OID to be assigned). Each
attribute value is one complete publisher CMS ContentInfo. The recipient [MAY]{class="may-chip"} also supply the proof
independently.

When the recipient requires publisher approval, the verifier [MUST]{class="must-chip"} match the artifact digest, name, and version to
the stage, check the exact signer set and each publisher signature, apply the recipient's algorithm policy, and
require independent authorization for the expected publisher. Report publisher approval separately from the
operator's signature and from the archive countersignature in [Registration/Approval](#registrationapproval).
Approval identifies the signed release. Evidence of actual execution requires a separate claim.

#### Historical verification

Timestamp collection remains optional. Current verification checks certificate and revocation status at the
recipient-selected current time. To accept a historical result, a verifier [MUST]{class="must-chip"} authenticate the RFC 3161 token for
each required primary stage signature and each required publisher signature separately. Check the signature-value
imprint, the independently trusted TSA path and policy, and revocation at the applicable time. Reject a token time
later than the recipient's independently selected reference time. Check the request nonce when the original
request is supplied. If the token qualifies, verify the signer's path and revocation at the authenticated time. An
archived CRL is usable only after issuer, scope, signature, and validity checks. An absent or invalid token gives no
trusted historical time.

An instrument can sign offline. A gateway can send the signature imprint to a TSA before a later glob commits to
that row's complete CMS bytes. A token obtained after the signer certificate expires cannot establish that the
signature existed while the certificate was valid. For an earlier row sealed by a later glob, changing the timestamp
or other unsigned attributes would invalidate the later glob. Finalize those attributes before writing a subsequent
glob. A gateway can attach a publisher proof to the terminal glob when an earlier glob has already been sealed.
Offline verification can use the retained token, certificate chains, CRLs, and independently selected trust.
