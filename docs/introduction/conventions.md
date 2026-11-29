# Notational Conventions

The key words [MUST]{class="must-chip"}, [MUST NOT]{class="must-not-chip"}, [REQUIRED]{class=must-chip}, [SHALL]{class=must-chip}, [SHALL NOT]{class=must-chip},
[SHOULD]{class="should-chip"}, [SHOULD NOT]{class="should-chip"}, [RECOMMENDED]{class=should-chip}, [MAY]{class="may-chip"}, and [OPTIONAL]{class=may-chip} in this
document are to be interpreted as described in BCP 14
[RFC 2119](https://www.rfc-editor.org/rfc/rfc2119)
[RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) when, and only when, they
appear in all capitals, as shown here.


## Controlled Vocabulary Terms

Throughout the specification, controlled-vocabulary terms are written as CURIEs
of the form `MS:1000511`, optionally with their names appended after a `|`, e.g.
`MS:1000511|ms level` and, where helpful, linked to their definition in the
[PSI-MS controlled vocabulary](https://www.ebi.ac.uk/ols4/ontologies/ms). When a term
is used as a `parameter` in JSON, it is represented using the [JSONSchema](../archive/param.md)
and when converted to a Parquet structure, it uses the group structure in the
[metadata table layout](../layouts/metadata-tables.md#the-parameters-list).
When a term name is converted into a Parquet column name, it appears in `code` font
with underscores, e.g. `ms_level`, optionally with its accession in parentheses that
are not part of the actual column name `ms_level (MS:1000511)`,
see [Column Naming](../layouts/metadata-tables.md#column-naming).

When describing term relationships, parent-child relationships follow the `is_a` relation.
When referring to a "child" term, this refers to any child term, direct or indirect.

## Byte Order

Unless otherwise noted, assume all binary values are encoded in little endian (LE) notation.
Parquet and Arrow uses LE storage as well.

## Code samples

This document describes both a file format and a set of suggested algorithms for
preparing data to be stored in that format. This includes snippets of Python code
to illustrate these operations, under the assumption that most technical programmers
will be able to read Python and that Python is effectively executable pseudocode.

The snippets rely on four components:

- **abstract base classes** from the Python standard library, used for type
  annotations;
- [**NumPy**](https://numpy.org/) v2.1, for array operations that are assumed to
  be understandable;
- [**SciPy**](https://scipy.org/) v1.11, for a small amount of linear regression
  solving;
- [**PyArrow**](https://arrow.apache.org/docs/python/index.html) v20.0, for
  operations on Apache Arrow arrays, which are conceptually equivalent to the
  in-memory representation of data stored in Parquet files.

All indexing is base-0.

!!! note "Algorithms are illustrative, not normative"
    Except where the prose explicitly uses RFC 2119 keywords, the code samples
    describe *one* correct way to produce conformant data. Implementations are
    free to use any method that yields an equivalent, conformant result.
