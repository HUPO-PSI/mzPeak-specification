# Auxiliary Data Arrays

When an array is present in an entry but is **not** encoded as a column in the
schema, it [MUST]{class=must-chip} be stored as an **auxiliary array**. This happens when mixing
different kinds of detectors in a single collection, and especially with
[diagnostic traces](../archive/entity-types.md), where every array might have a
different length along a shared time axis, or be sub-sampled.

Auxiliary data arrays have a schema similar to mzML's
[`binaryDataArray`](https://peptideatlas.org/tmp/mzML1.1.0.html#binaryDataArray), encoded in Parquet. They are
alternatively described by the JSON Schema
[`schema/auxiliary_array.json`](https://github.com/HUPO-PSI/mzPeak-specification/blob/main/schema/auxiliary_array.json)
which provides a better description of the high-level fields and roles, but does not specify exact storage.

## Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `name` | [`param`](../archive/param.md) | Yes | External reference: `<https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/param.json`> |
| `data` | `array` of `integer` | Yes | The encoded bytes of this array. They may be compressed or not according to `compression`. The binary data type is defined by `data_type`, is stored in little endian order. No base64 encoding is used. |
| `items` | `integer` | Yes | The number of items of the native data type in the data array. The expectation is that the data array's length divided by the size of the data type in bytes equals this number. |
| `data_type` | `string` | Yes | The binary data type stored in this array's bytes, e.g. integer, float, ASCII string, encoded as a CURIE. Must be a child of MS:1000518. |
| `compression` | `string` | Yes | The compression method applied to this array's bytes, encoded as a CURIE. Must be a child of MS:1000572. |
| `unit` | `string` or `null` | No | The unit of the measurements in this array, encoded as a CURIE. Must be a child of UO:0000000. |
| `parameters` | `array` of [`param`](../archive/param.md) | No | Additional parameters describing this data array |
| `data_processing_id` | `string` | No | The identifier for the data processing pipeline that created this array. |

### Property Details

**`name`** - [`param`](../archive/param.md) *(required)*

External reference: `<https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/param.json`>

**`data`** - `array` of `integer` *(required)*

The encoded bytes of this array. They may be compressed or not according to `compression`. The binary data type is defined by `data_type`, is stored in little endian order. No base64 encoding is used.

**`items`** - `integer` *(required)*

The number of items of the native data type in the data array. The expectation is that the data array's length divided by the size of the data type in bytes equals this number.

**`data_type`** - `string` *(required)*

The binary data type stored in this array's bytes, e.g. integer, float, ASCII string, encoded as a CURIE. Must be a child of MS:1000518.

*Examples:* `"MS:1000519"`, `"MS:1000523"`, `"MS:1001479"`

**`compression`** - `string` *(required)*

The compression method applied to this array's bytes, encoded as a CURIE. Must be a child of MS:1000572.

*Examples:* `"MS:1000574"`, `"MS:1000576"`, `"MS:1002312"`

**`unit`** - `string` or `null` *(optional)*

The unit of the measurements in this array, encoded as a CURIE. Must be a child of UO:0000000.

*Examples:* `"MS:1000040"`, `"MS:1000131"`, `"UO:0000012"`, `"UO:0000031"`

**`parameters`** - `array` of [`param`](../archive/param.md) *(optional)*

Additional parameters describing this data array

**`data_processing_id`** - `string` *(optional)*

The identifier for the data processing pipeline that created this array.

## Parquet Schema

??? info "Parquet Schema"
    ```text
    optional group auxiliary_arrays (List) {
      repeated group list {
        optional group item {
          required group data (List) {
            repeated group list {
              required int32 item (Int(bitWidth=8, isSigned=false));
            }
          }
          required group name {
            optional group value {
              optional int64   integer;
              optional double  float;
              optional binary  string (String);
              optional boolean boolean;
            }
            optional binary accession (String);
            required binary name (String);
            optional binary unit (String);
          }
          required binary data_type (String);
          required binary compression (String);
          required int64 items;
          optional binary unit (String);
          optional group parameters (List) {
            repeated group list {
              optional group item {
                optional group value {
                  optional int64   integer;
                  optional double  float;
                  optional binary  string (String);
                  optional boolean boolean;
                }
                optional binary accession (String);
                optional binary name (String);
                optional binary unit (String);
              }
            }
          }
          optional binary data_processing_id (String);
        }
      }
    }
    ```

!!! warning "Auxiliary arrays cannot be sliced"
    Because an auxiliary array is stored as an opaque encoded buffer rather than
    a first-class column, it **cannot** be searched or sliced without decoding
    the whole array — exactly as in mzML. The associated metadata row records the
    count in `number_of_auxiliary_arrays`, so a reader can cheaply decide whether
    the more expensive decoding step is worthwhile before attempting it.

## Data Type and Storage

Auxiliary arrays' data [MUST]{class="must-chip"} be stored as raw byte arrays in *little endian* order.
The data type for the data stored [MUST]{class="must-chip"} be written in the `data_type` field of
the auxiliary array structure referencing a child term of [MS:1000518|binary data type](http://purl.obolibrary.org/obo/MS_1000518)
such as [MS:1000523|64-bit float](http://purl.obolibrary.org/obo/MS_1000523) or
[MS:1000519|32-bit integer](http://purl.obolibrary.org/obo/MS_1000519). The Arrow type used to describe
the stored bytes is a `list<uint8>`, not a `binary` array, see the discussion in [chunked layout](chunked-layout.md#numpress-linear-encoding)
about how to store opaque byte arrays in Parquet and Arrow.

## Compression

Auxiliary arrays' data are stored as raw byte arrays, with no data type-specific transformations
to make them more compressible, but they receive the blanket compression codec and level that the
entire Parquet file receives. Their `compression` field [MUST]{class=must-chip} be [`MS:1000576|no compression`](http://purl.obolibrary.org/obo/MS_1000576)
if no compression is applied prior to the compression Parquet applies to the `auxiliary_arrays.list.item.data.list.item` column.
To apply a specific compression algorithm such as one of the MS-Numpress encodings to the data of a single entry *before* it
is compressed by Parquet, the writer [MUST]{class=must-chip} set the `compression` field for that entry to the appropriate controlled
vocabulary term descending from [`MS:1000572|binary data compression type`](http://purl.obolibrary.org/obo/MS_1000572)
and store the compressed bytes in the `data` column. Keep in mind that Parquet only sees the raw bytes,
not the native type of the data stored in the array, so it cannot properly use encodings to make the
data more compressible.

Readers [SHOULD]{class=should-chip} report that a compression method is not supported and return an error when attempting
to read an auxiliary array whose `compression` property they do not recognize.
