# Chunked Layout

The **chunked layout** treats one array — which must be sorted — as the "main"
axis, cutting it into non-overlapping chunks along that coordinate space, typically of a
fixed width (for example steps of 50 m/z; see [Splitting data into chunks](#splitting-data-into-chunks)) and taking the same segments from the parallel arrays.
The main axis chunks' start, end, and a repeated index are recorded as columns;
each array may then be stored as-is or with an opaque transform (delta encoding,
Numpress, …). The start/end interval permits granular random access along *both*
the main axis and the source index. The top-level schema node is named `chunk`,
and the entity index column [MUST]{class="must-chip"} be its first column.

All rows belonging to the same entity [MUST]{class="must-chip"} be contiguous, in ascending order of
chunk starting coordinate. As with the [point layout](point-layout.md), the
entity index column [MUST]{class="must-chip"} be stored in ascending order.

<div class="mzp-figure" markdown>
<img src="../../assets/img/chunked_layout.svg" alt="Chunked-layout schema: a top-level chunk group holding spectrum_index, mz_chunk_start and mz_chunk_end bounds, an encoded mz_chunk_values list, a chunk_encoding column, and an intensity list, with one table row per chunk." height="520"/>
</div>

<table class="chunk-table" markdown="0">
  <thead>
    <tr><th colspan="6">chunk</th></tr>
    <tr>
      <th>spectrum_index</th><th>mz_chunk_start</th><th>mz_chunk_end</th>
      <th>mz_chunk_values</th><th>chunk_encoding</th><th>intensity</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>1</td><td>200.012</td><td>249.982</td><td>[0.0013, …, 0.0013]</td><td>MS:1003089</td><td>[…]</td></tr>
    <tr><td>1</td><td>250.015</td><td>300.012</td><td>[0.0014, …, 0.0014]</td><td>MS:1003089</td><td>[…]</td></tr>
    <tr><td>1</td><td>500.3</td><td>548.82</td><td>[0.0014, …, 0.0015]</td><td>MS:1003089</td><td>[…]</td></tr>
    <tr><td>…</td><td>…</td><td>…</td><td>…</td><td>…</td><td>…</td></tr>
    <tr><td>2</td><td>200.013</td><td>250.01</td><td>[0.0013, …, 0.0013]</td><td>MS:1003089</td><td>[…]</td></tr>
    <tr><td>2</td><td>350.001</td><td>399.99</td><td>[0.0014, …, 0.0014]</td><td>MS:1003089</td><td>[…]</td></tr>
    <tr><td>2</td><td>400.01</td><td>450</td><td>[0.0013, …, 0.0014]</td><td>MS:1003089</td><td>[…]</td></tr>
  </tbody>
</table>

This example uses delta encoding for the m/z chunk values, which is reconstructed
with very high precision for 64-bit floats. The m/z values inside
`mz_chunk_values` are not visible to the page index, but the `_chunk_start` and
`_chunk_end` columns are. The chunk values remain subject to Parquet encodings,
so they can be byte-shuffled for further compression.

## Column naming rules

For consistency throughout this section, the token `<array_name>` is used to refer to the column name
for this array excluding the `prefix` in the `path`. For instance `chunk.mean_drift_time` would use
`mean_drift_time` for `<array_name>`.

1. **`<entity_type>_index`** (integer) — the index key for the entity this chunk
   belongs to.
2. **`<array_name>_chunk_start`** (same type as the coordinate array) — the first coordinate value in the
   chunk, inclusive. Its array-index `buffer_format` [MUST]{class="must-chip"} be `chunk_start`.
3. **`<array_name>_chunk_end`** (same type as the coordinate array) — the last coordinate value in the
   chunk, inclusive. Its array-index `buffer_format` [MUST]{class="must-chip"} be `chunk_end`.
4. **`<array_name>_chunk_values`** (list) — the encoded coordinates from
   `array_name` according to `chunk_encoding`. Its array-index `buffer_format`
   [MUST]{class="must-chip"} be `chunk_values`.
5. **`chunk_encoding`** (CURIE string) — how `<array_name>_chunk_values` were encoded;
   see [Chunk encodings](#chunk-encodings). Its array-index `buffer_format`
   [MUST]{class="must-chip"} be `chunk_encoding`.

All other columns are expected to be `list` arrays whose names are simply their
`array_name` (with `buffer_format` `chunk_secondary`), or surrogate arrays with
`buffer_format` `chunk_transform`.

## Splitting data into chunks

A chunk table may be partitioned in any pattern, as long as the chunks are
non-overlapping and ascending. The chunking procedure must be `null`-aware — in
particular, aware of the `null` pairs that mark masked regions. The granularity
is configurable, trading random-access granularity against compression
efficiency.

??? example "Python — partitioning into chunks of width *k* with null pairs present"
    ```python
    import pyarrow as pa

    def null_chunk_every(data: pa.Array, width: float) -> list[tuple[int, int]]:
        """
        Partition a sorted numerical array into segments spanning `width` units.
        This operation is null-aware, so sparse arrays can be partitioned.
        Returns the (start, end) index of each chunk.
        """
        start = None
        n = len(data)
        i = 0
        # Find the first non-null position
        while i < n:
            v = data[i]
            if v.is_valid:
                start = v.as_py()
                break
            else:
                i += 1

        # If a non-null position is never found, just return a single chunk
        if start is None:
            return [(0, n)]

        chunks = []
        offset = 0
        threshold = start + width
        i = 0
        while i < n:
            v = data[i]
            if v.is_valid:
                v = v.as_py()
                if v > threshold:
                    if ((i + 1) < n) and (not data[i + 1].is_valid):
                        while ((i + 1) < n) and (not data[i + 1].is_valid):
                            i += 1
                    # Avoid a chunk of length 1, especially a null point; if so,
                    # relax the width requirement.
                    if i - offset > 1:
                        chunks.append((offset, i))
                        offset = i
                    while threshold < v:
                        threshold += width
            # Look ahead: this value is null, but the next is not.
            elif ((i + 1) < n) and (data[i + 1].is_valid):
                i += 1
                v = data[i].as_py()
                if v > threshold:
                    i -= 1
                    chunks.append((offset, i))
                    offset = i
                    while threshold < v:
                        threshold += width
            i += 1
        if offset != n:
            chunks.append((offset, n))
        return chunks
    ```

??? info "Multi-dimensional chunking postponed for the future"
    Currently, chunking is only permitted in one dimension, the added complexity of chunking in multiple dimensions was not deemed necessary *yet*. Current instruments do not produce large enough and dense enough ion mobility dimensions to rival the m/z dimension for compression difficulty.

    There may come a time when data density is high enough that it becomes worthwhile to support by adding additional `chunk_start`, `chunk_end`, `chunk_encoding`, and `chunk_values` columns.

<figure class="mzp-figure wide">
    <img src="../../assets/img/chunking_process.svg" alt="The process of cutting the data array into chunks"/>
</figure>

When a chunk starts or ends on a `null`, use the nearest non-`null` value in the chunk for that boundary coordinate. If a chunk encoding
indicates that the start point is not included in the `chunk_values` array, it refers specifically to the value used for `chunk_start`. In this
case, seeing a `chunk_values` array that starts with a `null` indicates to the reader that the `chunk_start` is the *second* value in the array
since there [MUST NOT]{class=must-chip} be a run of more than two `null`s and the chunking algorithm splits null pairs at boundaries.

## Chunk encodings

### Basic encoding

> Chunk-encoding CV term: [`MS:1000576` — no compression](http://purl.obolibrary.org/obo/MS_1000576)

When storing centroids, or sparse data that are not similarly spaced but still wanting the chunked layout,
no special encoding of the chunk values is necessary. Values within each chunk are written as-is to the
`chunk_values` array. This does not improve compressibility, but it keeps a consistent schema for other
entries that *would* benefit from a different encoding.

!!! note
    The start point is *excluded* from the `chunk_values` array. `chunk_start` [MUST]{class="must-chip"} equal the first
    coordinate in the chunk, and readers [MUST]{class="must-chip"} copy it from the `chunk_start` column.

### Delta encoding

> Chunk-encoding CV term: [`MS:1003089` — truncation, delta prediction and zlib compression](http://purl.obolibrary.org/obo/MS_1003089)

When data lie on a locally (*almost*) uniform grid using 64-bit floats, compression improves by computing a delta
encoding of the coordinates. While the same encoding *could* be done on 32-bit floats, it [SHOULD NOT]{class="should-chip"} be done as
the loss of precision is substantial.

!!! note
    The start point is *excluded* from the `chunk_values` array. `chunk_start` [MUST]{class="must-chip"} equal the first
    coordinate in the chunk, and readers [MUST]{class="must-chip"} copy it from the `chunk_start` column.

??? example "Python — null-aware delta encode/decode"
    ```python
    import pyarrow as pa

    def null_delta_encode(data: pa.Array) -> pa.Array:
        """
        Delta-encode an Arrow array containing nulls. Nulls are encoded as null
        values and treated as 0.0 for the purpose of computing the next delta.
        """
        acc = []
        it = iter(data)
        # The first entry is the point of reference but not part of the delta
        # sequence unless it is `null`.
        last = next(it)
        if not last.is_valid:
            acc.append(last)

        for item in it:
            if item.is_valid:
                val = item.as_py()
                if last.is_valid:
                    acc.append(pa.scalar(val - last.as_py()))
                else:                       # treat the last value as 0.0
                    acc.append(item)
                last = item
            else:
                acc.append(item)            # carry the null forward
                last = item
        return pa.array(acc)


    def null_delta_decode(data: pa.Array, start: pa.Scalar) -> pa.Array:
        """Decode an Arrow array that was delta-encoded *with* nulls."""
        acc = []
        if not data[0].is_valid:
            if not data[1].is_valid:
                # started at a non-null value immediately followed by a null pair
                acc.append(start)
            start = pa.scalar(None, data.type)
        else:
            acc.append(start.as_py())
        last = start
        for item in data:
            if item.is_valid:
                val = item.as_py()
                if last.is_valid:
                    last = pa.scalar(val + last.as_py())
                    acc.append(last)
                else:                       # last value assumed zero
                    acc.append(item)
                    last = item
            else:
                acc.append(item)
                last = item
        return pa.array(acc)
    ```

### Numpress linear encoding

> Chunk-encoding CV term: [`MS:1002312` — MS-Numpress linear prediction compression](http://purl.obolibrary.org/obo/MS_1002312)

This uses the MS-Numpress linear-prediction method
([10.1074/mcp.O114.037879](https://www.mcponline.org/article/S1535-9476(20)33083-8/fulltext))
to compress the chunk values as raw bytes. Numpress produces a buffer of an
8-byte fixed point, a 4-byte value 0, a 4-byte value 1, and then a variable number of half-byte
residuals for all subsequent values. The array is therefore, by definition, not align-able
to a 4- or 8-byte type. It also has no concept of nullity, which makes it
**incompatible with [null marking](signal-data.md#null-marking)**.

To store Numpress-linear-encoded arrays, an extra column
`<array_name>_numpress_linear_bytes` is added alongside the
`<array_name>_chunk_values` column. It is a list of byte arrays
(`list<uint8>` in Arrow parlance — **not** `binary`; see the
[discussion of string-type optimization](https://arrow.apache.org/docs/format/Intro.html#variable-length-binary-and-string)).
Its array-index entry [MUST]{class="must-chip"} have `buffer_format` `chunk_transform` and the
same array type, array name, data type, unit, and data-processing ID as the
`_chunk_values` column. The `transform` field [MUST]{class="must-chip"} be `MS:1002312`. The
`_chunk_values` column for rows with its main axis encoded with MS-Numpress linear encoding
[MUST]{class=must-chip} be an empty list.

!!! note
    The start point is *included* in the encoded values array, it is a specific
    component of the Numpress-encoded bytes. The `chunk_start` column [MUST]{class="must-chip"} still
    contain this value.

!!! warning
    MS-Numpress linear encoding prevents Parquet encodings from helping to make
    the data more compressible. Compare against the [delta chunk encoding](#delta-encoding) with [byte stream split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#byte-stream-split-byte_stream_split--9) Parquet column encoding
    before assuming Numpress will always be better.

### Grid encoding

> Chunk-encoding CV term: [`MS:1003826` — coordinate grid encoding](http://purl.obolibrary.org/obo/MS_1003826)

This uses a pluggable coordinate model that maps *real* value to and from unsigned integer coordinates using
a pair of equations and a set of grid parameters. To store grid-encoded arrays for the chunk dimension, an
extra column group `<array_name>_grid` is added. Like in the [Numpress linear encoding](#numpress-linear-encoding)
case, the `<array_name>_chunk_values` column is populated with an empty list when the chunked dimension is
grid-encoded. The array index entry for `<array_name>_grid` column [MUST]{class="must-chip"} have `buffer_format` `chunk_transform` and
the same array type, array name, data type, unit, and data-processing ID as the `_chunk_values` column, and the
`transform` field [MUST]{class="must-chip"} be `MS:1003826`. The grid encoding is **incompatible with [null marking](signal-data.md#null-marking)**
as to avoid the complication of stacking encodings. A parallel intensity array may still be null marked.
Other arrays may be grid encoded using the same methods described here, such as an IM-MS spectrum's ion mobility array, if
desirable. In this case the array index entry should either define the data type, unit and array type for the column,
or copy from another column defining the same array type. Only one distinction is made in the encoding of the grid indices,
seen later in this section. When a grid model is used, it is encoded as a group/struct with the schema:

```
optional group <array_name>_grid {
    required binary grid_type (String);
    required group parameters (List) {
        repeated group list {
            required double item;
        }
    }
    required group indices (List) {
        repeated group list {
            required int32 item (Int(bitWidth=32, isSigned=false));
        }
    }
}
```

The `grid_type` column in the group is a string that contains the CV term CURIE for the model type deriving
from `MS:1003822|grid coordinate interpolation`, telling the reader how to use the other columns.  Currently,
there are two "open" grid model types, [`MS:1003824|linear grid interpolation parameters`](http://purl.obolibrary.org/obo/MS_1003824)
which uses a scaled simple least squares model and [`MS:1003825|square root grid interpolation parameters`](http://purl.obolibrary.org/obo/MS_1003825)
which does the same, but using the square root of real coordinates. The latter is a better theoretical fit for
time-of-flight mass analyzers, though it often lacks essential parameters from the hardware to be as accurate as
vendor proprietary models. There are provisions for adding vendor models or approximations of them to the
vocabulary.

The `parameters` column is a list of 64-bit floats that will be used to parameterize the grid model. The
order they are written is given by `grid_type`'s definition. The number of parameters [MAY]{class="may-chip"} vary within rows of the
same `grid_type` if the model permits it, and is expected to vary between different `grid_type` models in general.
These parameters are used in index/coordinate conversion. The `grid_type`'s term definition [MUST]{class="must-chip"} provide clear
explanation for parameter packing order, and at least directions on where to find the conversion equation definitions.

The `indices` column is a list of 32-bit unsigned integers that are mapped to the real 64-bit float coordinates
being encoded. These are produced for writing by using the grid model to convert real-valued coordinates *to* grid
indices. When reading, the grid model is used to convert *from* indices back to their equivalent real-valued
coordinates. It is possible that for some proprietary grids, only the *from* index conversion is publicly available,
or an approximation thereof. Whether the grid encodes the chunk dimension or not, the starting grid index [MUST]{class="must-chip"} be
included in the `indices` column's array. The chunk dimension's `indices` column [MUST]{class="must-chip"} be delta-encoded: its first element is the absolute
starting grid index and each following element is the difference to the previous index. This improves the compressibility of a sorted
array of indices. Secondary arrays [MUST NOT]{class="must-not-chip"} be delta-encoded: they are not sorted, indices use
unsigned storage, and negative deltas would not compress better than the absolute values. The indices use 32-bit
integers because this provides an immediate reduction in size vs. 64-bit floats, and 2<sup>32</sup>-1 should be sufficient resolution to cover the
real domain accurately. If it is not possible to accurately represent the data within 32 bits, the writer [SHOULD]{class="should-chip"}
fall back to another encoding.

It must be noted that *unless* using a vendor-defined encoding, this is likely to be a lossy transformation.
The user [SHOULD]{class="should-chip"} be able to set an error threshold for using the grid encodings. A model that would have errors
exceeding the given threshold [SHOULD]{class="should-chip"} fall back to use a different encoding. The linear grid can be
an order of magnitude less accurate than `MS-Numpress linear prediction` on profile data, but 30% smaller when
both are Zstandard compressed. On time-of-flight mass analyzers, the square root grid is marginally less accurate but
often produces better compression, 50% smaller than `MS-Numpress linear prediction` on the same profile data. This is
because its grid indices are more consistently spaced relative to the real data. Additionally, on quantities with
compressed dynamic ranges like ion mobility, the linear grid is equal to or more accurate than `MS-Numpress linear
prediction` while still being smaller.

#### Parquet column encoding for grid encoding columns

- The `grid_type` column should be encoded using `RLE_DICTIONARY`, the default behavior
- The `parameters` column's bit-level will vary from model to model, `RLE_DICTIONARY` is usually best still.
- The `indices` column, benefits from `BYTE_STREAM_SPLIT` most of the time, at least for the sorted dimension. However, when one index in particular dominates the result, such as when delta encoding profile data with consistent spacing or repeated values, `RLE_DICTIONARY` may still outperform it by a large margin.

<!-- TODO: Collect a larger corpus of data to plot this accuracy claim. -->

??? example "A worked example"

    The equations for [`MS:1003824|linear grid interpolation parameters`](http://purl.obolibrary.org/obo/MS_1003824) are given
    with coefficients intercept $b$, slope $a$ and scale $c$, stored as `[b, a, c]`, that is `[intercept, slope, scale]`, as in the definition of MS:1003824:

    *from index*: $f(i) = (b + a × i)×(1/c)$

    *to index*: $g(v) = (v × c - b)×(1/a)$

    or in Python

    ```python
    class LinearGrid:
        intercept: float
        slope: float
        scale: float

        def from_index(
            self, index: int | npt.NDArray[np.uint32]
        ) -> float | npt.NDArray[np.float64]:
            value = (self.intercept + index * self.slope) / self.scale
            if isinstance(value, np.ndarray):
                return value.astype(np.float64)
            return value

        def to_index(
            self, value: float | npt.NDArray[np.float64]
        ) -> int | npt.NDArray[np.uint32]:
            value = (value * self.scale - self.intercept) / self.slope
            if isinstance(value, np.ndarray):
                return (value + 0.5).astype(np.uint32)
            return int(value + 0.5)
    ```


    Given $b=95.0$, $a=3.75e-7$ and $c=1.0$ (stored in `parameters` as `[95.0, 3.75e-7, 1.0]`), the index `2190583200` maps to the coordinate `916.4687` using
    the *from index* equation, $(95.0 + 2190583200×3.75e-7)×(1/1)$. Conversely, the *to index* equation, $(916.4687×1 - 95.0)/3.75e-7$
    translates to the floating point number `2190583200.0` and truncates to the integer `2190583200`, reversing the transformation.

    The model [`MS:1003824|linear grid interpolation parameters`](http://purl.obolibrary.org/obo/MS_1003824) can be learned from the raw
    data directly using simple linear regression:

    ```python
    def fit(values: npt.NDArray[np.float64], low: float, high: float, scale: float = 1.0):
        # The maximum value a 32-bit unsigned integer can take on
        slots = 4294967295
        # The spacing between points on a grid from *low* to *high* with the *scale* multiplier
        # is given by the total distance between those two scaled points divided by the total
        # number of positions along a grid storable in a 32-bit integer.
        step_size = (high * scale - low * scale) / slots

        values = values * scale
        # The initial grid indices for these observed values
        indices = ((values - (low * scale)) / step_size).astype(np.uint32)

        x_mean = indices.mean()
        y_mean = values.mean()
        # Regress values on the initial indices
        x_sub_mean = indices - x_mean
        y_sub_mean = values - y_mean

        slope = x_sub_mean.dot(y_sub_mean) / x_sub_mean.dot(x_sub_mean)
        intercept = y_mean - slope * x_mean
        return np.array([intercept, slope, scale])
    ```



## Opaque array transforms for *other* dimensions

Sometimes a user would prefer to store data in arrays other than the main axis lossy, in non-uniform,
unaligned, or otherwise non-standard types that have no physical representation in Parquet. MS-Numpress's
short logged float (SLOF) and positive-integer encodings are good examples. While
Numpress-linear handles the coordinate dimension, opaque transforms can also
encode the *secondary* arrays in chunks. These columns are recorded in the array
index with `buffer_format` `chunk_transform`, and the `transform` field is the
CURIE for the relevant method — for example
[`MS:1002314`](http://purl.obolibrary.org/obo/MS_1002314) for MS-Numpress SLOF.
The column's physical type [MUST]{class="must-chip"} be a list of byte (`list<uint8>`) arrays, though the type in
the array index [MUST]{class="must-chip"} be the *decoded* array's real type. Column names
[SHOULD]{class="should-chip"} be of the form `<array_name>_<transform_name>_bytes`, e.g.
`intensity_numpress_slof_bytes`.

??? question "Transform name or accession code?"
    mzPeak uses a human readable name here, but it is not obviously stable. mzPeak could embed a CURIE in
    the column name like [MS_1002314](http://purl.obolibrary.org/obo/MS_1002314) instead for `intensity_MS_1002314_bytes`,
    but this is unnecessarily cryptic when the source of truth is the [array index](./signal-data.md#the-array-index)

### Opaque transforms and the array index

When *writing* a file with an opaque transform on a column, the writer [MUST]{class="must-chip"} ensure
that the necessary additional column to store the transformed value is present in the schema.
If the writer expects the untransformed column to be present as well, this column [SHOULD]{class="should-chip"}
be written, and the rules for [buffer priority](signal-data.md#buffer-priority-and-naming) applied.
There [MUST]{class="must-chip"} be an array index entry for each column. The transformed array index
entry [MUST]{class="must-chip"} set the appropriate CURIE in the `.transform` field, and the untransformed array
entry is left empty. Non-opaque transforms like null marking do not require this extra step. When more than one alternative
`chunk_transform` column is available, only one [SHOULD]{class="should-chip"} contain a non-empty, non-null value.

## Encoding Strategies Quick Reference

<figure id="chunk-encoding-quick-reference" class="mzp-figure wide" markdown>
![A quick reference diagram of encoding arrays in the chunked layout](../assets/img/chunk_encoding_processes.svg){: .panel-image }
<figcaption>The way information flows from a raw array through the various chunk encoding processes after partitioning</figcaption>
</figure>

## Decoding Strategies Quick Reference

<figure id="chunk-decoding-quick-reference" class="mzp-figure wide" markdown>
![A quick reference diagram of decoding arrays in the chunked layout](../assets/img/chunk_decoding_processes.svg){: .panel-image }
<figcaption>The steps to decoding each type of chunk encoding</figcaption>
</figure>

## Reading a single entry from the chunked layout

To read a single entry (spectrum, chromatogram, …) stored in chunks:

0. Identify which columns are annotated as `chunk_start`, `chunk_end`,
   `chunk_encoding`, and `chunk_values` in the
   [array index](signal-data.md#the-array-index). The `<entity_type>_index`
   column [MUST]{class="must-chip"} be the first column in the table, so it always has index 0.
1. Find the row group containing the entry's index value via the row-group
   metadata. Optionally, if the page index is available, find the row ranges of
   the pages that contain that index.
2. Read the selected row group (or page row range) and filter to rows whose
   `<entity_type>_index` equals the entry's index.
3. Process each selected row, decoding its `chunk_values` according to
   `chunk_encoding` and any `transform` in the array index, including both
   decoding null marking using information from the metadata table like the
   coordinate spacing model or opaque transforms stored in additional columns
   like Numpress linear encoding.
4. Unpack the `chunk_secondary` columns and apply any transforms, accumulating
   each column's arrays across rows.
5. If the entry has additional [auxiliary arrays](auxiliary-arrays.md), read and
   decode them from the metadata table.
