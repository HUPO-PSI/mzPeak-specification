# Metadata Tables

Mass spectra and other entities described in `mzPeak` are complex, multi-faceted entities.
Each facet is described by a `data_kind` associated with the `entity_type`. The columns of
a metadata table can vary widely based upon context, but they have the following rules:

For `data_kind == metadata`, the first column [MUST]{class="must-chip"} be named `index` and be an integer value that [MUST]{class="must-chip"}
be unique. It [MUST]{class="must-chip"} also be sorted and incremented by 1 for each new entity. This is akin to a primary
key in relational databases.

For all other kinds (e.g. `scans`, `precursors`, `selected_ions`, `products`), the first column [MUST]{class="must-chip"}
be `source_index` and be an integer value that *references* the `index` of the `metadata` table for the instance that this
row is associated. There may be zero or more rows with the same `source_index` value. This is akin to a foreign key in
relational databases. There [MAY]{class="may-chip"} be another column or a set of columns that function as a primary or
composite primary key. This will be defined by the particular file's schema.

In addition, all `data_kind` [MUST]{class=must-chip} support the following:

- There [MAY]{class="may-chip"} be a `parameters` column that is a list column as described [below](#the-parameters-list) in
  the [Controlled Vocabulary Terms](#controlled-vocabulary-terms) section. If there are nested columns, each
  `struct`-like group may have its own `parameters` column.
- Additional columns described in the [index file](../archive/index-file.md)'s column mapping may be present
  that map a controlled vocabulary term to a column as described in [Controlled Vocabulary Terms](#controlled-vocabulary-terms) section.
- Additional columns may be defined specifically for a combination of `entity_type` and `data_kind`.
- If a column value is `null`, treat its value as absent from that row. The `index` or `source_index` columns' values
  [MUST NOT]{class="must-chip"} be `null`.


## Column naming

When a column is not otherwise controlled by the schema, it is assumed to map to a parameter. The schemas that follow metadata tables
in this document will use specific names associated with CURIEs. These are the *canonical* names for those parameters, and writers [SHOULD]{class="should-chip"}
use them and readers [SHOULD]{class="should-chip"} expect them. While the correct meaning can always be recovered by using the [column mapping](#column-mapping)
process described below, some readers may be treating mzPeak component files like generic Parquet files, and will expect a stable, consistent
schema. Writers [MUST]{class=must-chip} [MUST]{class="must-chip"} prefix any column name not defined for the `entity_type` and `data_kind` in this specification with `opt_`. Column names [MAY]{class="may-chip"} be produced from controlled vocabulary terms by replacing any characters matching the regex
`/[^a-zA-Z0-9_]+/` with a `_`. Writers [SHOULD]{class="should-chip"} choose consistent names for non-standardized columns when the column does
not map to a controlled vocabulary term.

## Examples

### Example 1: `entity_type=spectrum` `data_kind=metadata`

This is the primary metadata table for mass spectra. There is an `index` column that uniquely identifies rows.

<div class="wide-table" markdown>
|   **index** | id                                         |   ms_level |       time |   scan_polarity | spectrum_representation   | spectrum_type   |   lowest_observed_mz |   highest_observed_mz |   number_of_data_points |   number_of_peaks |   base_peak_mz |   base_peak_intensity |   total_ion_current | data_processing_id   | parameters   | auxiliary_arrays   |   number_of_auxiliary_arrays | polynomial_delta_coordinate_interpolation_parameters                            |
|--------:|:-------------------------------------------|-----------:|-----------:|----------------:|:--------------------------|:----------------|---------------------:|----------------------:|------------------------:|------------------:|---------------:|----------------------:|--------------------:|:---------------------|:-------------|:-------------------|-----------------------------:|:--------------------------------------------------|
|       0 | controllerType=0 controllerNumber=1 scan=1 |          1 | 0.004935   |               1 | MS:1000128                | MS:1000579      |              200     |               1999.99 |                   13589 |               null |        810.415 |           1.47122e+06 |         7.12632e+07 |                      | []           | []                 |                            0 | [-2.21139275e-08  9.69754604e-11  6.05422863e-09] |
|       1 | controllerType=0 controllerNumber=1 scan=2 |          1 | 0.00789667 |               1 | MS:1000128                | MS:1000579      |              200.091 |               2000    |                   18177 |               null |        810.545 |      183839           |         1.29013e+07 |                      | []           | []                 |                            0 | [0.09090909]                                      |
|       2 | controllerType=0 controllerNumber=1 scan=3 |          2 | 0.0112183  |               1 | MS:1000127                | MS:1000580      |              231.389 |               1560.72 |                     null |               485 |        736.637 |      161141           |    586279           |                      | []           | []                 |                            0 |                                                   |
|       3 | controllerType=0 controllerNumber=1 scan=4 |          2 | 0.0228383  |               1 | MS:1000127                | MS:1000580      |              236.047 |               1636.43 |                     null |              1006 |        780.536 |       29161.9         |    441570           |                      | []           | []                 |                            0 |                                                   |
|       4 | controllerType=0 controllerNumber=1 scan=5 |          2 | 0.034925   |               1 | MS:1000127                | MS:1000580      |              203.222 |               1412.57 |                     null |               837 |        578.986 |        8601.8         |    114332           |                      | []           | []                 |                            0 |                                                   |
</div>

### Example 2: `entity_type=spectrum` `data_kind=selected_ions`

This is a secondary metadata file, it has `source_index` column. This identifies the `index` value of the `spectrum` row in the table above in [Example 1](#example-1-entity_typespectrum-data_kindmetadata). It has a second key, `precursor_index` denoting the index of the precursor spectrum that the selected ion was isolated in. When there is only one selected ion per spectrum, this will look unique, but this isn't guaranteed!

<div class="wide-table" markdown>
|   source_index |   precursor_index | selected_ion_index |   selected_ion_mz |   charge_state |  peak_intensity |   ion_mobility_value | ion_mobility_type   | parameters   |
|---------------:|------------------:|------------------:|------------------:|---------------:|-----------------:|---------------------:|:--------------------|:-------------|
|              2 |                 1 |                 0 |           810.789 |            null |      1.99404e+06 |                  null |                null | []           |
|              3 |                 1 |                 1 |           837.345 |            null | 999937           |                  null |                null | []           |
|              4 |                 1 |                 2 |           725.362 |            null | 313667           |                  null |                null | []           |
</div>

## Controlled Vocabulary Terms

Like mzML, mzPeak makes heavy use of controlled vocabularies to represent rich
metadata. mzPeak uses CV terms in three ways:

1. **As columns.** When a term is used as a column name, that column's values are
   either the defined value of the term's expected type (e.g. via
   `has_value_type`) *or* a CURIE for a child (via `is_a`) of the column-name term. For
   example:
    - The column [`spectrum_representation` (MS:1000525)](http://purl.obolibrary.org/obo/MS_1000525)
      holds CURIEs for a child term, [`MS:1000127`](http://purl.obolibrary.org/obo/MS_1000127) "centroid spectrum"
      or [`MS:1000128`](http://purl.obolibrary.org/obo/MS_1000128) "profile spectrum", as appropriate for the spectrum
      in that row. If the CURIE is `null`, then no value is added for that term. These [column mappings](#column-mapping)
      [MUST]{class="must-chip"} set `term_marker` to `true` and use a string or large string value type for storage. For standardized columns
      defined in this document, the `term_marker` [MAY]{class="may-chip"} be omitted.
    - If a row needs more than one child of a parent term that has no has_value_type, a writer [MAY]{class=may-chip} represent the second
      term as a boolean column mapped to that term. A `true` value there indicates the presence of the value-less term and
      `false` or `null` indicate its absence. These [column mappings](#column-mapping) [MUST]{class="must-chip"} set `term_marker` to `true`.
          - This is useful for cases like [`dissociation_method` (MS:1000044)](http://purl.obolibrary.org/obo/MS_1000044)
            being used to express the primary dissociation method [`MS:1000598|electron transfer dissociation`](http://purl.obolibrary.org/obo/MS_1000598)
            but also need to record a supplementary dissociation method [`MS:1002679|supplemental collision-induced dissociation`](http://purl.obolibrary.org/obo/MS_1002679).
    - The column [`ms_level` (MS:1000511)](http://purl.obolibrary.org/obo/MS_1000511)
      holds an integer value.
1. **As structural elements.** In several places, such as the
   [array index](signal-data.md#the-array-index), CURIEs reference named
   concepts that explain the semantics of a data structure without changing its
   shape.
2. **As pluggable metadata carriers** in `parameters` arrays, analogous to
   `<cvParam/>` in mzML. Every schema facet of a metadata table may carry a
   `parameters` column. Writers [MUST NOT]{class="must-not-chip"} write the same parameter to both
   the `parameters` list and as a column to avoid differences in interpretation
   depending upon which copy is promoted, or if the two values would need to be
   considered in combination to understand the semantics.

### The `parameters` list

The `parameters` column may be present in any `struct`-like group of a metadata table. It
[MUST]{class="must-chip"} be a list of the following schema:

```
group field_id=-1 parameters (List) {
  repeated group field_id=-1 list {
    group field_id=-1 item {
      group field_id=-1 value {
        optional int64   field_id=-1 integer;
        optional double  field_id=-1 float;
        optional binary  field_id=-1 string (String);
        optional boolean field_id=-1 boolean;
      }
      optional binary field_id=-1 accession (String);
      binary field_id=-1 name (String);
      optional binary field_id=-1 unit (String);
    }
  }
}
```

The `parameters.list.item.value` group has a slot for each data type, so a
parameter can take exactly one of these value types. Unused slots [MUST]{class="must-chip"} be
`null`. A value with all slots set to `null` has `null` as its value. A small number of PSI-MS-defined parameters may have a list of
values instead of a scalar. When list-valued parameters are not promoted to columns,
their values [MUST]{class="must-chip"} be serialized as JSON strings in the `string` slot.
A reader recognizes a JSON-encoded list by the term's `has_value_type`. Parquet's `variant` type is
still experimental and not widely supported. As the `variant` type's support matures,
value storage for parameters may change to use it in the future.

A parameter [MAY]{class="may-chip"} carry a unit, given as a CV-term CURIE in
`parameters.list.item.unit`. Units are currently drawn from the Unit Ontology (UO) and the
PSI-MS controlled vocabulary. As with mzML's `<userParam/>`, an *uncontrolled*
parameter may be stored simply by leaving `parameters.list.item.accession` empty.

!!! note "Naming and column promotion"
    - Parquet columns [MUST]{class="must-chip"} be uniquely named. If the same parameter appears more
      than once in a single row or vary in units between rows, it [MUST]{class="must-chip"} be stored in the `parameters` column.
    - Writers [SHOULD]{class="should-chip"} promote parameters that are present with zero or one times per row
      to *columns* unless there is ambiguity or insufficient context. This is more space-efficient
      and enables predicate filtering. Examples where ambiguity might prevent promotion:
        - The parameter may be repeated, but until all records are written, it is impossible to know.
        - The parameter is a user-defined term, leaving it up to the implementation to know whether it may be repeated multiple times for the same row.
        - The parameter's value type varies from case to case (e.g. sometimes a number, sometimes a string)

<figure class="mzp-figure narrow" markdown>
![A flowchart for deciding when to promote a parameter](../assets/img/parameter_promotion.svg)
<figcaption>
When writing a parameter, the writer may apply this sequence of steps to decide when to promote
a parameter to a column.
</figcaption>
</figure>

### Typing parameter values

When a term has a value and it is stored in the `parameters` list, the value
[MUST]{class="must-chip"} use one of the value types in the fixed schema above. When a term is
instead promoted to its own column, the value may use any Parquet data type.
This flexibility lets writers pick an appropriate size and precision, but it can
create redundant reader code. A column expected to hold an integer might be
written as an 8-, 16-, 32-, or 64-bit integer, signed or unsigned. Some
programming languages handle this naturally with dynamic typing or generics,
others need a separate implementation per physical type.

Recommended physical types:

- **Integral values that are *not* indices or identifiers** - prefer signed 32-
  or 64-bit, as needed to cover the value's domain.
- **Indices or identifiers represented as integers** - prefer unsigned 32- or
  64-bit. Dictionary encoding reduces most cases to ~8 bits per value on disk
  anyway if the number of unique values is relatively small.
- **Floating-point values** - prefer 64-bit doubles unless precision is truly of
  no concern. For repetitive values (e.g. collision energy), dictionary encoding
  drops the on-disk cost well below 32 bits per value.
- **Strings and lists** - prefer 64-bit offsets ("large strings"/"large lists")
  when defining the embedded Arrow schema, but write code that supports both 32-
  and 64-bit offsets. This matters especially for strings, where the offset is a
  *byte* offset, not an item offset.

### Column mapping

the column name [MUST]{class=must-chip} be named according to the following rules. Every column that this specification does
not define [MUST]{class=must-chip} have a corresponding entry in the file's [file index](../archive/index-file.md)'s column
mappings.

1. If defined by the schema in this standard, match the *expected* name, often derived from the CV-term's name.
2. Otherwise, begin with the prefix `opt_` followed by a unique name that is descriptive of the value being stored.
     1. If the value is a CV-term, the term's name cleaned as described in [column naming](#column-naming)
     2. If not, provide a succinct unique name in the column name after the `opt_` prefix, with a more complete name defined
        in the column mapping.

#### For Writers: Matching Rules

Some column mappings produce wide rules matching multiple terms, while others match a narrow set of terms. While it is not
reasonable to define a complete topological sorting of column mapping rules, writers are *encouraged* to match narrow column
mappings to controlled vocabulary terms before matching wider rules. Care is needed when dealing with overlapping term trees
such as with [`MS:1000044|dissociation method`](http://purl.obolibrary.org/obo/MS_1000044). See [Example 5](#example-5-entity_typespectrum-data_kindprecursors) for
what this might look like.

#### Traversing a column mapping instruction

Column mappings' `.path` attribute tells the reader where to find the column corresponding to the parameter.
As described in the [index documentation](../archive/index-file.md#column-mapping), the path skips over the
layers of the file schema denoting lists and elements. For top-level objects, this is the column name itself.

Here are two `scans` table column mappings (JSON)

```json
[
  {
    "name": "preset scan configuration",
    "path": "preset_scan_configuration",
    "accession": "MS:1000616"
  },
  {
    "name": "scan window lower limit",
    "path": "scan_windows.scan_window_lower_limit",
    "accession": "MS:1000501",
    "unit": "MS:1000040"
  }
]
```

They refer to this Parquet schema:

```
required group scan_schema {
  int64 source_index (Int(bitWidth=64, isSigned=false));
  optional int64 scan_index (Int(bitWidth=64, isSigned=false));
  optional double scan_start_time;
  optional int32 preset_scan_configuration (Int(bitWidth=32, isSigned=false)); <<< first mapping, `preset_scan_configuration`
  optional binary filter_string (String);
  optional float ion_injection_time;
  optional double ion_mobility_value;
  optional binary ion_mobility_type (String);
  optional int32 instrument_configuration_id (Int(bitWidth=32, isSigned=false));
  optional binary spectrum_reference (String);
  ...
  optional group scan_windows (List) {
    repeated group list {
      optional group item {
        optional float scan_window_lower_limit; <<< second mapping, `scan_windows.scan_window_lower_limit` skips the `list.item` tokens.
        optional float scan_window_upper_limit;
      }
    }
  }
}
```

With the table rendered in [example 3](#example-3-entity_typespectrum-data_kindscans).

### Example 3: `entity_type=spectrum` `data_kind=scans`

<div class="wide-table" markdown>
|   source_index |   scan_index |   scan_start_time | *preset_scan_configuration* <<< | filter_string                                        |   ion_injection_time |   instrument_configuration_id | scan_windows |
|---------------:|-------------:|------------------:|------------------------------:|:-------------------------------------------------------|---------------------:|------------------------------:| --------:|
|              0 |            0 |        0.004935   |                           1 | FTMS + p ESI Full ms [200.00-2000.00]                    |             68.2275  |                             0 | [{**scan_window_lower_limit <<<** : 200, scan_window_upper_limit: 2000}]
|              1 |            1 |        0.00789667 |                           2 | ITMS + p ESI Full ms [200.00-2000.00]                    |              2.07659 |                             1 | [{**scan_window_lower_limit**: 200, scan_window_upper_limit: 2000}]
|              2 |            2 |        0.0112183  |                           3 | ITMS + c ESI d Full ms2 810.79@cid35.00 [210.00-1635.00] |              7.99301 |                             1 | [{**scan_window_lower_limit**: 210, scan_window_upper_limit: 1635}]
|              3 |            3 |        0.0228383  |                           4 | ITMS + c ESI d Full ms2 837.34@cid35.00 [220.00-1685.00] |             15.5505  |                             1 | [{**scan_window_lower_limit**: 220, scan_window_upper_limit: 1685}]
</div>

In the first case, [MS:1000616|preset scan configuration](https://ontobee.org/ontology/MS?iri=http://purl.obolibrary.org/obo/MS_1000616) maps to `preset_scan_configuration` with values `[1, 2, 3, 4, ...]`. The second is more complex as it maps [MS:1000501|scan window lower limit](https://ontobee.org/ontology/MS?iri=http://purl.obolibrary.org/obo/MS_1000501) to a column nested under the `scan_windows` list with values `[200, 200, 210, 220, ...]`. This arrangement encourages readers to use some form of tree traversal approach.

### Example 4: `entity_type=spectrum` `data_kind=metadata`

This example returns to the main spectrum metadata table, adding an example `term_marker` column.
The `opt_calibration_spectrum` column is mapped to the term [`MS:1000928|calibration spectrum`](http://purl.obolibrary.org/obo/MS_1000928).
When the column contains the value `true`, this term [MUST]{class="must-chip"} be present in that row's spectrum, otherwise
it [MUST]{class="must-chip"} be absent, not indicated through any other method. In this example, the denoted spectra
are used solely to measure the lock mass for post-acquisition mass calibration, and contain no analytes of
interest otherwise and could be ignored by another piece of software not interested in calibration spectra.

```json
[
  {
    "name": "ms level",
    "path": "ms_level",
    "accession": "MS:1000511"
  },
  {
    "name": "scan polarity",
    "path": "scan_polarity",
    "accession": "MS:1000465"
  },
  {
    "name": "spectrum representation",
    "path": "spectrum_representation",
    "accession": "MS:1000525",
    "term_marker": true
  },
  {
    "name": "spectrum type",
    "path": "spectrum_type",
    "accession": "MS:1000559",
    "term_marker": true
  },
  {
    "name": "calibration spectrum",
    "path": "opt_calibration_spectrum",
    "accession": "MS:1000928",
    "term_marker": true
  }
]
```

<div class="wide-table" markdown>
|   index | id                          |   ms_level |      time |   scan_polarity | spectrum_representation   | opt_calibration_spectrum   |
|--------:|:----------------------------|-----------:|----------:|----------------:|:--------------------------|:---------------------------|
|       0 | merged=1 function=3 block=1 |          1 | 0.0270333 |               1 | MS:1000128                | True                       |
|       1 | merged=2 function=1 block=1 |          1 | 0.03705   |               1 | MS:1000128                | False                      |
|       2 | merged=3 function=2 block=1 |          2 | 0.0456167 |               1 | MS:1000128                | False                      |
|       3 | merged=4 function=1 block=2 |          1 | 0.0542    |               1 | MS:1000128                | False                      |
|       4 | merged=5 function=2 block=2 |          2 | 0.0627667 |               1 | MS:1000128                | False                      |
</div>

### Example 5: `entity_type=spectrum` `data_kind=precursors`

This example visits a subset of the precursor metadata table for a triggered EThcD run. It shows examples of `term_marker` columns denoting child terms
in `activation.dissociation_method` and `term_marker` columns denoting presence/absence in `activation.opt_MS_1002678_supplemental_beam_type_dissociation`. The
former tells the reader what kind of dissociation method was used on each scan, alternating between `MS:1000133|collision-induced dissociation`, `MS:1000422|beam-type collision-induced dissociation` and `MS:1000598|electron transfer dissociation`, the primary dissociation method. The latter marks which rows have the
`MS:1002678|supplemental beam-type collision-induced dissociation` in addition to the `dissociation_method` column's value. Because `MS:1002678` is a child term of
`MS:1000044`, it needs to be defined using `term_marker` with a boolean value to avoid having two columns tied to `MS:1000044` directly. This also lets the reader
now quickly filter on rows which contain a supplemental dissociation method directly. Without it the supplemental dissociation method term would need to be stored in
the `parameters` list, and be invisible to most basic query mechanisms. Some but not all query engines support list traversal, but such operations are more
complicated to specify and have to deal with the less efficient storage model of the `parameters` list in any case. Both of these columns are nested under the
`activation.` prefix, which is a `group` in the Parquet schema. This is an organizational nicety for Parquet, but when translated to Arrow, this produces a `struct`
type column with multiple children. Readers that use column statistics need to take these nested columns into account.

```json
[
  {
    "name": "dissociation method",
    "path": "activation.dissociation_method",
    "accession": "MS:1000044",
    "term_marker": true
  },
  {
    "name": "collision energy",
    "path": "activation.collision_energy",
    "accession": "MS:1000045",
    "unit": "UO:0000266"
  },
  {
    "name": "supplemental beam-type collision-induced dissociation",
    "path": "activation.opt_MS_1002678_supplemental_beam_type_dissociation",
    "accession": "MS:1002678",
    "term_marker": true
  }
]
```

<div class="wide-table" markdown>
|   source_index |   precursor_index | activation. dissociation_method  |  activation. collision_energy |   activation. opt_MS_1002678_supplemental_beam_type_dissociation |
|---------------:|------------------:|:---------------------------------|------------------------------:| ---------------------------------------------:|
|           6705 |              6683 | MS:1000422                       |                       28      | False
|           6706 |              6683 | MS:1000598                       |                       33.0785 | True
|           6707 |              6683 | MS:1000133                       |                       30      | False
|           6708 |              6683 | MS:1000598                       |                       33.0785 | True
|           6709 |              6683 | MS:1000133                       |                       30      | False
</div>

## Column statistics

Parquet can store statistics, including the minimum value, maximum value, and null count at the row group
and data page level for each column. Writers [MUST]{class="must-chip"} write column chunk statistics.
This makes it easy to determine the minimum and maximum value for any given parameter. For instance, inferring
the m/z ranges covered by an acquisition can be done by reading the minimum [lowest observed m/z (MS:1000528)](http://purl.obolibrary.org/obo/MS_1000528)
and maximum [highest observed m/z (MS:1000527)](http://purl.obolibrary.org/obo/MS_1000527) statistics without
needing to traverse the entire list of values in both columns. When these columns contain no non-null values
their statistics will also be null, so readers must allow for this as well.
