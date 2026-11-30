# Signal Data Model

## Arrays and columns

In mass spectrometry it is common to speak of a spectrum *having* an m/z array,
as a synonym for having been measured in the m/z dimension, with a parallel
intensity array giving the abundance of the signal at each m/z. In mzML, the two
dimensions may even use different physical data types on different spectra in the
same file, and there are legitimate use-cases for that.

mzPeak can store array data in two ways:

- **As a column** in a signal data layout — the array is burned into the
  schema and registered in the [array index](#the-array-index). It is encoded
  directly by Parquet, subject to Parquet's adaptive encoding and compression,
  and — crucially — can be searched and sliced via the page index.
- **As an [auxiliary array](auxiliary-arrays.md)** — stored in the associated
  metadata table's `*.auxiliary_arrays` value for that entity's row. Auxiliary
  arrays can be individually configured by the writer (custom compression, data
  type, decoding, or cvParams), but they **cannot** be searched or sliced
  without decoding the entire array, just as in mzML.

### Sorted arrays and axes

Currently, the *sorting rank 1* array is assumed to be the axis around which all
other values are arranged. Sorting rank 0 is the index, which does not represent
a measurement. Any arrays that are shorter or longer than this axis [MUST]{class="must-chip"} be
stored as auxiliary arrays instead. The sorting rank 0 array is still the `index`
array but it does not define the signal itself nor vary within an entry so it
always has the same length as the sorting rank 1 array.

!!! warning "Re-sort unsorted ranked arrays"
    When writing, if an array that has a sorting rank is not sorted with respect to its rank,
    the entry's data arrays [MUST]{class="must-chip"} be re-sorted accordingly. Failing to do so introduces
    integrity errors. This often occurs with ion mobility-mass spectrometry data.

    To sort along multiple dimensions, the writer [SHOULD]{class="should-chip"} first arrange dimensions by ascending
    sorting rank, then proceed to sort by the lowest rank dimension, and break ties in rank *i* with
    rank *i+1*, until no ties remain or there are no higher sorting ranks. If no higher sorting ranks
    are available to break ties, then all orderings of tied coordinates are equally valid.

## The Array Index

To annotate what kind of array a column *is*, mzPeak stores a JSON-serialized
**array index** in the [Parquet key–value metadata](../foundations/parquet.md#the-metadata-keyvalue-pairs).
It is a list of structures describing each array using controlled vocabulary. A
column is part of the Parquet schema and must always exist with a homogeneous
value type (or be `null`) for each row. Its `prefix` attribute names the root node
of the schema under which all arrays are nested. As a result `prefix` with the value `"point"`
indicates the [point layout](point-layout.md) is used and the value `"chunk"` indicates that
the [chunked layout](chunked-layout.md) is used.

The array index is stored in the Parquet metadata of the
[`data_arrays`](../archive/data-kinds.md) or [`peaks`](../archive/data-kinds.md) files under
`<entity_type>_array_index` e.g. `spectrum_array_index` for spectra or
`chromatogram_array_index` for chromatograms, and `wavelength_spectrum_array_index` for UV-Viz wavelength
spectra. The same key name construction is used for all signal data layouts regardless of
`data_kind`.

```json
{
  "prefix": "point",                  // The root under which all arrays are nested. Hints layout.
  "entries": [
    {
      "context": "spectrum",          // This array describes a spectrum
      "path": "point.spectrum_index", // Column path in the Parquet schema
      "data_type": "MS:1000522",      // CV term for the data type of this array
      "array_type": "MS:1003870",     // CV term for the array itself
      "array_name": "index array",    // Human-readable name; also where a custom
                                      //   `non-standard array` name is stored
      "unit": null,                   // Values have no unit
      "buffer_format": "index",       // This column is an index along the actual layout
      "transform": null,              // No transformation applied
      "data_processing_id": null,     // Use the entry's, else the run's data-processing method
      "buffer_priority": "primary",
      "sorting_rank": 0               // Sorted within entries; other arrays sort after
    },
    {
      "context": "spectrum",          // This array describes a spectrum
      "path": "point.mz",             // Column path in the Parquet schema
      "data_type": "MS:1000523",
      "array_type": "MS:1000514",
      "array_name": "m/z array",
      "unit": "MS:1000040",           // Values are in m/z
      "buffer_format": "point",       // This column uses the point layout
      "transform": null,
      "data_processing_id": null,
      "buffer_priority": "primary",   // Default column for m/z queries
      "sorting_rank": 1               // Sorted within entries after sorting_rank 0
    },
    {
      "context": "spectrum",
      "path": "point.intensity",
      "data_type": "MS:1000521",
      "array_type": "MS:1000515",
      "array_name": "intensity array",
      "unit": "MS:1000131",           // Detector counts
      "buffer_format": "point",
      "transform": null,
      "data_processing_id": null,
      "buffer_priority": "primary",
      "sorting_rank": null            // Imposes no sorting order on the data
    }
  ]
}
```

This array index describes the table shown for the
[point layout](point-layout.md). It is governed by the JSON Schema
[`schema/array_index.json`](https://github.com/HUPO-PSI/mzPeak-specification/blob/main/schema/array_index.json).

### Buffer format

Depending on the signal data layout in use, arrays are stored in different
formats. The available `buffer_format` values are:

| `buffer_format` | Used by | Meaning |
| :-- | :-- | :-- |
| `index` | *any* | This array is an index that runs parallel to the actual measure values. The index value is the same across the entire entry for a single entity. |
| `point` | [point](point-layout.md) | The array is stored in the point layout. The point layout is all-or-nothing, **every** array other than the index [MUST]{class="must-chip"} be `point` (see [Conformance](../conformance.md#validation)). |
| `chunk_values` | [chunked](chunked-layout.md) | The "main" axis values bounded between a chunk's start and end, encoded for better compressibility (in addition to Parquet's own encoding). |
| `chunk_start` | [chunked](chunked-layout.md) | The starting value of the main axis for the chunk, inclusive. |
| `chunk_end` | [chunked](chunked-layout.md) | The ending value of the main axis for the chunk, inclusive. It [MUST]{class=must-chip} be less than the next chunk's `chunk_start`. |
| `chunk_encoding` | [chunked](chunked-layout.md) | A CURIE indicating how `chunk_values` was encoded. |
| `chunk_secondary` | [chunked](chunked-layout.md) | Values of an array other than the main axis for the chunk. |
| `chunk_transform` | [chunked](chunked-layout.md) | A decomposed representation of an array in the chunk: opaquely transformed raw bytes (e.g. MS-Numpress) or a struct defined by the transform (e.g. grid encoding). May appear *in addition* to a referenced `chunk_values` or `chunk_secondary` column. |

The chunked layout currently supports a single chunking dimension. A file in the
chunked layout [MUST]{class="must-chip"} include a `chunk_start`, `chunk_end`, `chunk_encoding`, and
`chunk_values` column *exactly once* each. This applies even if the `chunk_values` column
is empty due to an opaque transform like MS-Numpress linear encoding being applied. The
array index entries for the `chunk_start`, `chunk_end`, and `chunk_encoding` copy all fields
from `chunk_values` *except* `path`, `transform` and `buffer_format`. `chunk_encoding` *always*
contains a string value regardless of the `data_type` field.

### Buffer priority and naming

In Parquet, all column names and types must be known before writing, and no two
columns may share the same name and path. Normally there is one coordinate
column (e.g. m/z or time) and one intensity column. If there are intensity arrays
with different units or data types, they must be defined as separate arrays in
the array index and therefore have distinct names. While uncommon for spectra,
this is unavoidable for [diagnostic traces](../archive/entity-types.md) stored as
chromatograms.

For ergonomics, common columns should have simple, consistent names. This makes
files easier to use from raw Parquet tooling. The most common version of each
array type (as defined by the implementation) [SHOULD]{class="should-chip"} have a `buffer_priority`
of `primary` and receive a short, consistent name. The recommended short names:

| Accession | Name | Column name |
| :-- | :-- | :-- |
| MS:1000514 | m/z array | `mz` |
| MS:1000515 | intensity array | `intensity` |
| MS:1000516 | charge array | `charge` |
| MS:1000517 | signal to noise array | `signal_to_noise` |
| MS:1000595 | time array | `time` |
| MS:1000617 | wavelength array | `wavelength` |
| MS:1002530 | baseline array | `baseline` |
| MS:1002529 | resolution array | `resolution` |
| MS:1002893 | ion mobility array | `ion_mobility` |
| MS:1003007 | raw ion mobility array | `raw_ion_mobility` |
| MS:1002816 | mean ion mobility array | `mean_ion_mobility` |
| MS:1003154 | deconvoluted ion mobility array | `deconvoluted_ion_mobility` |
| MS:1003008 | raw inverse reduced ion mobility array | `raw_inverse_reduced_ion_mobility` |
| MS:1003006 | mean inverse reduced ion mobility array | `mean_inverse_reduced_ion_mobility` |
| MS:1003155 | deconvoluted inverse reduced ion mobility array | `deconvoluted_inverse_reduced_ion_mobility` |
| MS:1003153 | raw ion mobility drift time array | `raw_drift_time` |
| MS:1002477 | mean ion mobility drift time array | `mean_drift_time` |
| MS:1003156 | deconvoluted ion mobility drift time array | `deconvoluted_drift_time` |

All instances of an array type which do not have `buffer_priority = primary` [MUST]{class="must-chip"}
have `buffer_priority = secondary`. If a single entity has multiple arrays of the same
type, only one [SHOULD]{class="should-chip"} be non-`null` for any given entry. The `null`-only versions [SHOULD]{class="should-chip"}
be skipped.

## Indexing

In any signal data layout, the 0th column below the group node (e.g. `point`, `chunk`) [MUST]{class="must-chip"} be the entry index.
It is named `<entity_type>_index`, has a `buffer_format` of `index`, and its `array_type` is [`MS:1003870|index array`](http://purl.obolibrary.org/obo/MS_1003870).
It [MUST]{class="must-chip"} have a `data_type` of [`MS:1000522|64-bit integer`](http://purl.obolibrary.org/obo/MS_1000522) and it [MUST]{class="must-chip"}
be *unsigned*, the PSI-MS vocabulary not supporting unsigned integers at this time. Unless otherwise noted, it is assumed
to have `sorting_rank` 0. An example is shown in the JSON text in [The Array Index](#the-array-index) section.

### Parallel time index

In addition to the `<entity_type>_index` column, the writer [MAY]{class="may-chip"} include a parallel
`<entity_type>_time` column which [MUST]{class="must-chip"} store the first [scan start time](http://purl.obolibrary.org/obo/MS_1000016)
associated with that entity, stored as a scalar float64. This applies naturally to mass spectra, but is redundant
for chromatograms or traces. Its array index entry has a `buffer_format` of `index`, an `array_type` of
[`MS:1000595|time array`](http://purl.obolibrary.org/obo/MS_1000595), a `unit` of [`UO:0000031|minute`](http://purl.obolibrary.org/obo/UO_0000031)
and a `data_type` of [`MS:1000523|64-bit float`](http://purl.obolibrary.org/obo/MS_1000523).

## Data arrays, encoding, transformations, and Parquet

Parquet can write [page indices](https://parquet.apache.org/docs/file-format/pageindex/)
on any *leaf* column, based on the value being stored *before* its
[encoding](https://parquet.apache.org/docs/file-format/data-pages/encodings/) and
[compression](https://parquet.apache.org/docs/file-format/data-pages/compression/).
This means a transformation that obscures the stored value from the page index
also disables predicate filtering on it. The techniques below are written in terms
of spectra but apply more broadly.

### Numerical precision

There are no strict rules about which *physical* data types must be used for particular data arrays. Similar logic to that described in the [metadata tables section](metadata-tables.md#typing-parameter-values) should be applied here. For instance, that m/z arrays may be 32-bit floats or 64-bit doubles at the discretion of the writer. Some instrument vendors do not even export 64-bit precision values, defeating the purpose of storing them at 64-bit precision. If the [delta encoding](./chunked-layout.md#delta-encoding) is used, 64-bit doubles [SHOULD]{class="should-chip"} still be used for accurate reconstruction. Likewise, intensity arrays may be 32-bit float, 64-bit double, or even 32-bit integers. The writer [SHOULD]{class="should-chip"} choose how to most compactly store their data. Since all data are stored in Parquet, all physical values are stored according to their encoding as described in [the Parquet documentation](https://parquet.apache.org/docs/file-format/data-pages/encodings/), which is little endian in all cases.

Opting for lossy compression like MS-Numpress carries its own precision costs. See [(4)](../reference/references.md) for more details.

### Zero run stripping

Some vendors produce profile arrays with large "empty" regions of zero-intensity
points along a semi-regular m/z axis. These regions hold little information, so
all but the first and last zero-intensity points of a run are removed. This is
only meaningful for profile data. Readers [SHOULD]{class="should-chip"} assume that zero runs have
been stripped. Writers [MAY]{class="may-chip"} strip zero runs, it is recommended but not
required. Zero run stripping is not marked by a transform term, but [SHOULD]{class="should-chip"} be marked
in the [data processing method](../archive/data_processing.md) using the
[`MS:1003901|zero intensity point trimming`](http://purl.obolibrary.org/obo/MS_1003901)
term. Most run formats do not store zero runs and might only produce them at read time if requested.
Readers are not required to do so, though they may use either the coordinate
spacing model stored in `polynomial_delta_coordinate_interpolation_parameters` derived in the
[Null marking](#null-marking) section or the grid model if the [grid encoding](chunked-layout.md#grid-encoding)
is provided in the chunked layout.

A *zero run* is a sequence of three or more zero values, reduced to just its
first and last positions. Runs at the start of an array keep only the last position,
runs at the end of an array keep only the first position, and an array of only zeros keep no
positions. Zero runs can be very long and, outside of scenarios that assume a complete coordinate
grid, provide little value. If a zero run needs to be reconstructed beyond the flanking points, the
same method used for filling [null-marked](#null-marking) values can extend the run.

??? example "Python — finding the positions that are *not* part of a zero run"
    ```python
    def find_where_not_zero_run(data: Sequence[Number]) -> Sequence[int]:
        """
        Construct a list of positions that are not part of a zero run.

        A zero run is any position *i* such that:
          1. ``x[i] == 0``
          2. ``(i == 0) or (x[i - 1] == 0)``
          3. ``(i == (len(x) - 1)) or (x[i + 1] == 0)``

        Builds a position list to extract these positions from ALL dimension arrays
        for this entity, not just the current array.
        """
        n = len(data)
        n1 = n - 1
        was_zero = False
        acc = []
        i = 0
        while i < n:
            v = data[i]
            if v is not None:
                if v == 0:
                    if (was_zero or (len(acc) == 0)) and ((i < n1 and data[i + 1] == 0) or i == n1):
                        pass
                    else:
                        acc.append(i)
                    was_zero = True
                else:
                    acc.append(i)
                    was_zero = False
            else:
                acc.append(i)
                was_zero = False
            i += 1
        return np.array(acc, dtype=np.uintp)
    ```

### Null marking


???+ warning "Spectra only"

    The following section has been evaluated primarily for mass spectra. It [MUST NOT]{class=must-chip} be applied to
    chromatograms or wavelength spectra until it has been evaluated for general accuracy there.

For spectra with many small gaps, even zero-run stripping leaves too much
unhelpful information. Instead, mzPeak replaces the flanking zero-intensity points
with `null` m/z and intensity values; Parquet then skips storing the expensive
32- and/or 64-bit values, retaining only the validity-bitmap bit. Separately, we
fit a simple m/z-spacing model by intensity weighted least squares of the form:

$$
    \delta mz \sim \beta_0 + \beta_1\,mz + \beta_2\,mz^2 + \epsilon
$$

where $δ mz = mz_i - mz_{i-1}$, the difference between two consecutive m/z values.

If null marking is used zero run stripping [MUST]{class="must-chip"} be used.

Not all data will produce a solvable linear system of equations. Writers [SHOULD]{class="should-chip"}
attempt to fit the weighted least squares regression and if that fails, fall back on
the global second median of $δ mz$ (the median of all values <= the median).
Writers [SHOULD NOT]{class="should-chip"} use a rank other than 2 or a different weighting for
equivalence across implementations. A rank of 2 fits both the
evenly spaced and variably ascending spacing data well enough to produce accurate solutions,
and does not increase the computational burden or risk of an unsolvable model.

??? example "Python — fitting the weighted least-squares spacing model"
    ```python
    import numpy as np
    from numpy import typing as npt
    from scipy.linalg import solve_triangular

    class DeltaCurveRegressionModel:
        beta: npt.NDArray

        def __init__(self, beta: npt.NDArray):
            self.beta = beta

        @classmethod
        def fit(cls, mz_array: npt.NDArray, delta_array: npt.NDArray, weights: npt.NDArray | None = None, rank: int=2):
            if weights is None:
                weights = np.ones(len(mz_array))

            raw = mz_array[1:]
            w = weights[1:]
            y = delta_array

            # Build the design matrix
            data = [np.ones_like(raw)]
            for i in range(1, rank + 1):
                data.append(raw**i)
            data = np.stack(data, axis=-1)

            # Use the QR decomposition to solve the weighted least-squares problem
            # to estimate weights predicting δ m/z.
            # https://stats.stackexchange.com/a/490782/59613
            chol_w = np.sqrt(w)
            qr = np.linalg.qr(chol_w[:, None] * data)
            v = qr.Q.T.dot(chol_w * y)
            beta = solve_triangular(qr.R, v)

            # Numerically equivalent to and more stable than the direct inversion
            # beta = np.linalg.inv((data.T * w).dot(data)).dot(data.T * w).dot(y)
            return cls(beta)

        def predict(self, mz: float) -> float:
            acc = self.beta[0]
            for i in range(1, len(self.beta)):
                acc += self.beta[i] * mz ** i
            return acc
    ```

When reading null-marked data, use either the local second-median \(\delta mz\)
for groups of values with more than one point, or the learned model for that
spectrum to compute the m/z spacing for singleton points, achieving an accurate
reconstruction. Because the non-zero m/z points are unchanged, a peak's apex or
centroid is unaffected. If a peak is composed of only three points, including the
two zero-intensity flanks, no meaningful peak model can be fit anyway, so the
minuscule angle change is effectively lossless.

The model parameters learned for each entry [MUST]{class="must-chip"} be stored in that entry's
row in the associated metadata table, as `polynomial_delta_coordinate_interpolation_parameters`.

<figure class="mzp-figure" markdown>
![Reconstruction-error plot for a Thermo dataset: m/z deviation after null marking is negligible across the mass range.](../assets/img/thermo_null_marking_err.png)
![Reconstruction-error plot for a Sciex dataset using delta encoding plus null marking, showing the small m/z deviation introduced.](../assets/img/sciex_null_marking_delta_encoding_error.png)
<figcaption>
m/z deviation after null marking is negligible across the mass range for a Thermo dataset and a Sciex dataset.
</figcaption>
</figure>

All MS-Numpress compression methods remain available and may still give superior size
reduction, at the cost of slightly larger accuracy loss. Using Numpress is a
*transformation* that requires the [chunked layout](chunked-layout.md).

#### Finding flanking zero pairs

Zero-intensity points on the flanks of peaks still cost non-trivial storage in
sparse datasets. This step matches *only* the zero-intensity points that occur on
the flanks of profile peaks — not all zero-intensity points. Once found, these
indices construct the `null` mask (the Arrow "validity bitmap"), which is
equivalent to how a Parquet column chunk would represent them.

??? example "Python — masking positions that are two zeros in a row"
    ```python
    from collections.abc import Sequence
    from numbers import Number
    import numpy as np
    from numpy import typing as npt

    def is_zero_pair_mask(data: Sequence[Number]) -> "np.typing.NDArray[np.bool_]":
        '''Create a boolean mask for positions composed of two zeroes in a row.'''
        n = len(data)
        n1 = n - 1
        was_zero = False
        acc = []
        for i, v in enumerate(data):
            if v == 0:
                if was_zero or (i < n1 and data[i + 1] == 0):
                    acc.append(True)
                else:
                    acc.append(False)
                was_zero = True
            else:
                acc.append(False)
                was_zero = False
        return np.array(acc)
    ```

#### Decoding null pairs

Decoding null pairs — undoing null marking — means finding regions bounded by two
`null`s (or by the start of the array and a `null`, or a `null` and the end of
the array), then filling the null values with either a locally estimated value
(when more than one value is available to estimate the median delta) or the
regression model described above (for a single point).

Unpaired `null` values [MAY]{class="may-chip"} appear only as the first or last `null` value in array;
any other unpaired `null` is an unrecoverable error. Writers [MUST NOT]{class="must-not-chip"} emit a run of three or more `null`
values, or a region bounded by `null`s that contains no non-null values; readers [SHOULD]{class="should-chip"} report such input as an error. When using
the chunked layout this applies to each chunk's value array as well, making each chunk
independently decodable.

The locally estimated value [SHOULD]{class="should-chip"} be the second median of the spacing of the
current segment's non-`null` values. The regression model predicts the spacing
from the single non-null value of a segment that has only one.

??? example "Python — filling *null*-marked values"
    ```python
    from collections.abc import Sequence
    from numbers import Number
    import numpy as np
    from numpy import typing as npt
    import pyarrow as pa

    def find_pairs(mask: Sequence[bool]) -> Sequence[int]:
        """
        Construct index ranges between pairs of ``True`` values in ``mask``.

        The first and last ranges include the start and end of the array even if
        the mask does not begin/end with a ``True``. The result has two columns:
        the start and end indices of each span between two ``True`` values (or the
        array termini).

        .. warning::
          This can fail or produce incorrect output if there are runs of ``True``
          values longer than 2. Buffer all data for an entry before calling this
          so that batches do not artificially disrupt pairs.
        """
        parts = []
        indices = np.where(mask)[0]
        if len(indices) == 0:
            return np.array([[0, len(mask)]])
        if indices[0] != 0:
            parts.append([0])
        parts.append(indices)
        if indices[-1] != len(mask) - 1:
            parts.append([len(mask) - 1])
        indices = np.concat(parts)
        indices = indices.reshape((-1, 2))
        indices[:, 1] += 1
        return indices


    def estimate_median_delta(data: Sequence[Number]) -> tuple[Number, npt.NDArray]:
        """Find the 2nd median of ``np.diff(data)`` — a crude spacing estimate."""
        deltas = np.diff(data)
        median = np.median(deltas)
        deltas_below = deltas[deltas <= median]
        median = np.median(deltas_below)
        return median, deltas_below


    def fill_nulls(data: pa.Array, common_spacing: DeltaCurveRegressionModel) -> npt.NDArray:
        """Fill ``null`` values using ``common_spacing`` or a locally estimated median delta."""
        pair_indices = find_pairs(data.is_null())

        chunks = []
        for (start, end) in pair_indices:
            chunk = np.asarray(data.slice(start, end - start))
            n = len(chunk)
            has_real = chunk[~np.isnan(chunk)]
            n_has_real = len(has_real)
            if n_has_real == 1:
                # A singleton point with one or two sides to pad
                if n == 2:
                    if np.isnan(chunk[0]):
                        chunk[0] = chunk[1] - common_spacing.predict(chunk[1])
                    else:
                        chunk[1] = chunk[0] + common_spacing.predict(chunk[0])
                elif n == 3:
                    dx = common_spacing.predict(chunk[1])
                    chunk[0] = chunk[1] - dx
                    chunk[2] = chunk[1] + dx
                else:
                    raise Exception(f'Invalid singleton chunk: {chunk}')
            else:
                # A run of values — estimate a more accurate delta from the data
                dx, _ = estimate_median_delta(has_real)
                if np.isnan(chunk[0]):
                    chunk[0] = chunk[1] - dx
                if np.isnan(chunk[-1]):
                    chunk[-1] = chunk[-2] + dx
            chunks.append(chunk)
        return np.concat(chunks)
    ```

### Null semantics for signal data

Unless otherwise noted, readers [SHOULD]{class="should-chip"} treat `null` values in the sorting-rank-1
array of an entry as governed by this model, with parallel `null` values
in any intensity arrays read as `0`. The sorting array, e.g. m/z array, [MUST]{class=must-chip} carry a `transform` of
[`MS:1003902|zero intensity point trimming interpolation`](http://purl.obolibrary.org/obo/MS_1003902),
which indicates that a model will be used to interpolate the values of the `null`s.
The intensity array [MUST]{class=must-chip} carry a `transform` of [`MS:1003901|zero intensity point trimming`](http://purl.obolibrary.org/obo/MS_1003901)
which indicates that `null` values will be replaced with `0`.
All other values at those points are read as-is, with null semantics meaning the
value was absent. Writers using null marking [SHOULD]{class="should-chip"} use `null` only for the
first sorting dimension and its associated intensity value; all other columns
should be written as-is. The [`MS:1003901|zero intensity point trimming`](http://purl.obolibrary.org/obo/MS_1003901) transform
[MAY]{class="may-chip"} be used independently of [`MS:1003902|zero intensity point trimming interpolation`](http://purl.obolibrary.org/obo/MS_1003902)
which indicates that `null` values are filled with 0s regardless of whether a
parallel `null` is present in another array. This leads to a smaller reduction in
file size but is completely lossless in every sense, unlike zero run stripping, which
is only lossless when the zero-filled regions are added at read time.

## Zero Stripping And Null Marking Encoding Quick Reference

<figure class="mzp-figure wide">
<img src="../../assets/img/null_marking_encoding.svg" title="A quick visual reference showing the different stages of zero run stripping and null marking for writers" />
<figcaption>
The steps involved in zero run stripping, spacing model fitting and null marking for writers
</figcaption>
</figure>


## Null Marking Decoding Quick Reference

<figure class="mzp-figure wide">
<img src="../../assets/img/null_marking_decoding.svg" title="A quick visual reference showing the different stages of decoding null marking for readers" />
<figcaption>
The steps involved in decoding null marked data for readers
</figcaption>
</figure>


