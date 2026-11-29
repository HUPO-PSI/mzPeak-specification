## Controlled And Custom Metadata Values.

The controlled vocabulary/ontology (CVs) parameter or `cvParam` is the foundation of mzPeak's flexible metadata model. Like [mzML](https://www.psidev.info/mzml),
mzPeak uses parameters to add metadata to an entity in an extensible way. The controlled vocabularies define semantics for a set of common terms
used for parameters with `accession` tied back to the CV, but if a suitable term does not exist a user is free to add arbitrary parameters without
an accession. In mzPeak, a parameter whose `accession` is absent or `null` is uncontrolled, like a `userParam` in mzML.

Parameters attached to a CV will have an `accession`, a human readable name, and may be related to other terms through the hierarchical definition.
These relationships may constrain its acceptable value types, which units it may be associated with, and the contexts it is appropriate in. Readers
[MUST]{class=must-chip} identify controlled parameters by accession. Writers [SHOULD]{class=should-chip} write the name that the controlled vocabulary gives the term. Readers
[MUST NOT]{class=must-chip} reject a parameter whose name differs.

A parameter may be used in three contexts in mzPeak. One is in the JSON metadata, where this JSON schema is most appropriate. The other two are in
Parquet tables as either columns, or as a member of the `parameters` list of structs, which are both described in greater detail in the
[metadata table layout](../layouts/metadata-tables.md).

### Value Types In JSON Metadata

The Parquet `parameters` list column in [metadata table layout](../layouts/metadata-tables.md#the-parameters-list) specifically stores
list-type values as JSON strings. Parameters in the file metadata are free to use list-type values without conversion to
strings. The string conversion is purely a workaround for Parquet's homogenous storage.

Numerical values in JSON may be integral or floating point according to their controlling CV term's `has_value_type` relation.
When ambiguity exists between the two, assume a value floating point number.
