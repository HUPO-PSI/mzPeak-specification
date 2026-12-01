# Spectra

Spectra are described by several files: a **signal** file
(`spectra_data.parquet`), an optional **peaks** file (`spectra_peaks.parquet`),
and a set of **metadata** files described below.

## Signal data disposition

When writing signal data, **profile** data goes in `spectra_data.parquet` and **centroid** data goes in
`spectra_peaks.parquet`, *always*. When a file contains both for the same spectrum, both files are present.
The `spectra_metadata.parquet` row carries both a [`number_of_data_points (MS:1003060)`](http://purl.obolibrary.org/obo/MS_1003060)
and a [`number_of_peaks (MS:1003059)`](http://purl.obolibrary.org/obo/MS_1003059) column so a reader knows which file(s) to
read. Absence of either of these columns implies that that modality does not exist, or the presence of a value of `null` or 0.
A reader [SHOULD]{class="should-chip"} allow the caller to indicate which representation it wants.

For timsTOF-style data that is centroid in m/z but profiled in ion mobility, it is treated as centroid
for the m/z dimension and stored in `spectra_peaks.parquet`. Writers [SHOULD]{class=should-chip} write the column
[`ion_mobility_frame_representation (MS:1003439)`](http://purl.obolibrary.org/obo/MS_1003439)
for such spectra, to tell the reader whether the ion mobility centroids have been picked.

## Spectrum signal data - `spectra_data.parquet`

```json
{
  "name": "spectra_data.parquet",
  "entity_type": "spectrum",
  "data_kind": "data_arrays"
}
```

The spectrum signal data is encoded using either
[point layout](../layouts/point-layout.md) or
[chunked layout](../layouts/chunked-layout.md). The entity index column [MUST]{class="must-chip"}
be named `spectrum_index`, and a co-located time column, if written, [SHOULD]{class="should-chip"}
be named `spectrum_time`. Non-mass spectra (UV, DAD) belong in
[`wavelength_spectra_data.parquet`](wavelength-spectra.md).

When using [null marking](../layouts/signal-data.md#null-marking), follow the
[null semantics for signal data](../layouts/signal-data.md#null-semantics-for-signal-data)
carefully for profile data.

!!! warning "Profile only"
    Only **profile** spectra are written here. Centroid spectra - including
    centroid views of profile spectra when both modes are stored - [MUST]{class="must-chip"}
    instead be written to [`spectra_peaks.parquet`](#spectrum-peak-data-spectra_peaksparquet).
    The number of points written here for a spectrum [MUST]{class="must-chip"} be recorded in the
    [`number_of_data_points (MS:1003060)`](http://purl.obolibrary.org/obo/MS_1003060)
    column of `spectra_metadata.parquet`, to support read planning.

### Recommended Parquet encodings

| Column | Encoding |
| :-- | :-- |
| `spectrum_index` | [delta encoding](https://parquet.apache.org/docs/file-format/data-pages/encodings/#delta-encoding-delta_binary_packed--5) - ideal for repetitive or slowly increasing integers. |
| `spectrum_time` | [byte stream split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#byte-stream-split-byte_stream_split--9) |
| m/z arrays | [byte stream split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#byte-stream-split-byte_stream_split--9) (byte shuffling), or [RLE dictionary](https://parquet.apache.org/docs/file-format/data-pages/encodings/#dictionary-encoding-plain_dictionary--2-and-rle_dictionary--8) when there is ion-mobility data. |
| ion-mobility arrays | [RLE dictionary](https://parquet.apache.org/docs/file-format/data-pages/encodings/#dictionary-encoding-plain_dictionary--2-and-rle_dictionary--8); byte shuffling tends not to help. Consider increasing the dictionary page size. |
| intensity arrays | When stored as integers as some instruments do, [byte stream split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#byte-stream-split-byte_stream_split--9) (byte shuffling) can efficiently reduce size, but shows limited benefit for floating point storage |

When grid encoding is used on any array, [byte stream split](https://parquet.apache.org/docs/file-format/data-pages/encodings/#byte-stream-split-byte_stream_split--9) on the grid indices is usually the best choice.

## Spectrum peak data - `spectra_peaks.parquet`

```json
{
  "name": "spectra_peaks.parquet",
  "entity_type": "spectrum",
  "data_kind": "peaks"
}
```

The spectrum peak lists, stored separately from the raw signal in
`spectra_data.parquet`. The entity index column [MUST]{class="must-chip"} be named
`spectrum_index`, and a co-located time column, if written, [SHOULD]{class="should-chip"} be named
`spectrum_time`. Any centroid spectra [MUST]{class="must-chip"} be written here, not to
`spectra_data.parquet`. The number of peaks written for a spectrum [MUST]{class="must-chip"} be
recorded in the
[`number_of_peaks (MS:1003059)`](http://purl.obolibrary.org/obo/MS_1003059) column
of `spectra_metadata.parquet`, to support read planning.

## Spectrum metadata - `spectra_metadata.parquet`

```json
{
  "name": "spectra_metadata.parquet",
  "entity_type": "spectrum",
  "data_kind": "metadata"
}
```

This table uses the [metadata table](../layouts/metadata-tables.md) layout.

- **`index`** (uint64) - the ascending 0-based index. [MUST]{class="must-chip"} increment by 1 per
  entry and [SHOULD]{class="should-chip"} be written in time-sorted ascending order. This is the
  primary key for the `spectrum` facet and the root unit of addressability.
- **`id`** (string) - the "nativeID" string identifier, formatted per a
  [native identifier format](http://purl.obolibrary.org/obo/MS_1000767). The
  specific format [SHOULD]{class="should-chip"} be given in the [file-level metadata](../archive/index-file.md#file-level-metadata)
  as given by the `file_description.source_file.parameters` where `source_file.id` == `run.default_source_file_id`,
  as in mzML. If multiple sources are mixed in a file, this parsing may instead be resolved by considering the
  source file from the paired `scan.spectrum_reference`'s source file, or in the event the spectrum is an average
  across multiple runs with different schemas, no nativeID schema may be applicable.
  If no source files are present, this identifier is free text.
- **`time`** (float64) - the data-acquisition start time. [SHOULD]{class="should-chip"} be
  replicated from the parallel `scan` facet for simpler filtering; for a spectrum
  with multiple scans it [SHOULD]{class="should-chip"} be the minimum value if the run is in
  acquisition-time order. The time unit [MUST]{class="must-chip"} be [`UO:0000031|minute`](http://purl.obolibrary.org/obo/UO_0000031).
- [**`ms_level (MS:1000511)`**](http://purl.obolibrary.org/obo/MS_1000511) (unsigned integer) - the MS stage number
- **`data_processing_id`** (string) - the `id` of a `data_processing` that governs this spectrum if it differs from
  `run.default_data_processing_id`; `null` otherwise. This applies to how spectrum properties were calculated.
  Data arrays for this spectrum inherit these as well unless they specify a data processing method in the
  [array index](../layouts/signal-data.md#the-array-index).
- **`parameters`** (list) - controlled or uncontrolled parameters; see
  [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
- **`number_of_auxiliary_arrays`** (integer) - the count of
  [auxiliary arrays](../layouts/auxiliary-arrays.md) in this row's
  `auxiliary_arrays` column; lets a reader cheaply decide whether to decode them.
- **`auxiliary_arrays`** (list) - structures describing arrays that did not fit
  the [arrays-and-columns](../layouts/signal-data.md#arrays-and-columns)
  constraints. These may be large; load eagerly with care.
- [**`polynomial_delta_coordinate_interpolation_parameters`**](http://purl.obolibrary.org/obo/MS_1003821) (list of float64) -
  parameters of the m/z delta model used to reconstruct [null-marked data](../layouts/signal-data.md#null-marking).
  There is no fixed length requirement, and this value [MAY]{class="may-chip"} be `null` or empty if no model
  was learned. Polynomial coefficient terms [MUST]{class="must-chip"} be written in ascending power, including any
  zeros.
- [**`spectrum_representation (MS:1000525)`**](http://purl.obolibrary.org/obo/MS_1000525)
  (CURIE string) - e.g.
  [`MS:1000128`](http://purl.obolibrary.org/obo/MS_1000128) "profile spectrum" or
  [`MS:1000127`](http://purl.obolibrary.org/obo/MS_1000127) "centroid spectrum". If multiple representations are
  available, writers [SHOULD]{class="should-chip"} use [`MS:1000128`](http://purl.obolibrary.org/obo/MS_1000128).
- [**`scan_polarity (MS:1000465)`**](http://purl.obolibrary.org/obo/MS_1000465)
  (int8) - `1` (positive [`MS:1000130`](http://purl.obolibrary.org/obo/MS_1000130)), `-1` (negative [`MS:1000129`](http://purl.obolibrary.org/obo/MS_1000129)), or `null`.
- [**`spectrum_type (MS:1000559)`**](http://purl.obolibrary.org/obo/MS_1000559)
  (CURIE string) - a child of MS:1000559, e.g. MS1 spectrum
  ([`MS:1000579`](http://purl.obolibrary.org/obo/MS_1000579)), MSn spectrum
  ([`MS:1000580`](http://purl.obolibrary.org/obo/MS_1000580)).
- [**`number_of_data_points (MS:1003060)`**](http://purl.obolibrary.org/obo/MS_1003060)
  (integer) - profile points stored in `spectra_data.parquet`.
- [**`number_of_peaks (MS:1003059)`**](http://purl.obolibrary.org/obo/MS_1003059)
  (integer) - discrete peaks stored in `spectra_peaks.parquet`.
- [MAY]{class="may-chip"} supply a child of [`MS:1003058`](http://purl.obolibrary.org/obo/MS_1003058) (spectrum property)
  one or more times - e.g. base peak m/z, total ion current.
    - [`total_ion_current (MS:1000285)`](http://purl.obolibrary.org/obo/MS_1000285)
    - [`base_peak_mz (MS:1000504)`](http://purl.obolibrary.org/obo/MS_1000504)
    - [`base_peak_intensity (MS:1000505)`](http://purl.obolibrary.org/obo/MS_1000505)
    - [`highest_observed_mz (MS:1000527)`](http://purl.obolibrary.org/obo/MS_1000527)
    - [`lowest_observed_mz (MS:1000528)`](http://purl.obolibrary.org/obo/MS_1000528)
    - [`lowest_observed_ion_mobility (MS:1003437)`](http://purl.obolibrary.org/obo/MS_1003437)
    - [`highest_observed_ion_mobility (MS:1003438)`](http://purl.obolibrary.org/obo/MS_1003438)
- [MAY]{class="may-chip"} supply a child of [`MS:1000499`](http://purl.obolibrary.org/obo/MS_1000499) (spectrum attribute)
  one or more times - e.g.
    - [`spectrum_title (MS:1000796)`](http://purl.obolibrary.org/obo/MS_1000796).
    - [`ion_mobility_frame_representation (MS:1003439)`](http://purl.obolibrary.org/obo/MS_1003439)
- [`spectra_combination (MS:1000570)`](http://purl.obolibrary.org/obo/MS_1000570) (CURIE string) - how multiple scans were combined to construct this spectrum. [MUST]{class="must-chip"} be a child term of [`MS:1000570|spectra combination`](http://purl.obolibrary.org/obo/MS_1000570) such as [`MS:1000795|no combination`](http://purl.obolibrary.org/obo/MS_1000795) or [`MS:1000571|sum of spectra`](http://purl.obolibrary.org/obo/MS_1000571). If this column is absent or `null`, readers [MUST]{class=must-chip} treat this value as [`MS:1000795|no combination`](http://purl.obolibrary.org/obo/MS_1000795).

### Reading spectra with both profile and centroid data available

When reading spectra from mzPeak files, the user might want the profile representation even if the centroids are available, or vice-versa.
Readers should provide methods for accessing the different modalities, and what to do if the desired modality is not available. This is a
new problem, compared to mzML, which stored one and exactly one representation. For instrument vendors, who bundle their peak picking algorithm
with the reading library, this is a non-issue.

<figure class="mzp-figure" id="reading-profile-centroid-flow-fig" markdown>
<img src="../../assets/img/profile-or-centroid.svg" alt="How to decide how to read spectra with multiple modalities" />
<figcaption>Decision flow for reading spectrum signal based upon spectrum metadata</figcaption>
</figure>

As shown [above](#reading-profile-centroid-flow-fig), when the user requests a spectrum, they indicate which spectrum and optionally
their preferred modality. The reader consults the metadata table to see if there is data of the requested modality available, and if so
opens that facet and reads the rows associated with it according to the file's layout. If the required modality is not available, then
empty arrays are returned, according to the facet's [array index](../layouts/signal-data.md#the-array-index). If no modality is requested,
the reader tries one modality if available before falling back to the other one. Which one the reader falls back to first is up to the
implementation or configured by the user.


## Spectrum scan metadata - `spectra_metadata_scans.parquet`

```json
{
  "name": "spectra_metadata_scans.parquet",
  "entity_type": "spectrum",
  "data_kind": "scans"
}
```

This table uses the [metadata table](../layouts/metadata-tables.md) layout.

A scan or acquisition from the original raw file used to create a spectrum.

- **`source_index`** (uint64) - the `index` of the spectrum this scan belongs to
  (foreign key).
- **`scan_index`** (uint64) - the ascending 0-based index, incrementing by 1 per
  entry; uniquely identifies a scan, especially with multiple scans per spectrum
  (summing/averaging), chained together to form ion mobility frames while preserving the original data.
- **`spectrum_reference`** (string) - another spectrum corresponding to this
  scan, `null` otherwise. For local spectra, its `id`; for *external*
  sources, a [USI](https://www.psidev.info/usi) [SHOULD]{class="should-chip"} be used. For unpublished
  collections, use `USI000000` as the collection identifier with the `id` of a
  source file in `file_description.source_files`. This might happen when summing and
  averaging spectra to improve signal quality (e.g. building a consensus spectrum), or
  when collating spectra across ion mobility measurements into an ion mobility frame.
  If the spectrum is not known, but the source file is, the `id` may be omitted.
- [**`scan_start_time`**](http://purl.obolibrary.org/obo/MS_1000016) (float64) - The [scan start time](http://purl.obolibrary.org/obo/MS_1000016)
  denotes the time that an analyzer started a scan, relative to the start of the run. Its unit [MUST]{class="must-chip"} be [`UO:0000031|minute`](http://purl.obolibrary.org/obo/UO_0000031).
- **`instrument_configuration_id`** (uint32) - the `instrument_configuration` governing this scan referenced by `id`.
- **`parameters`** (list) - controlled or uncontrolled parameters; see
  [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
- **`ion_mobility_value`** (float64) - optional ion-mobility measurement for this
  scan. If multiple ion mobility values are used and combined on the instrument, such as with a FAIMS compensation voltage ramp, the writer [SHOULD]{class="should-chip"} record multiple `scan` records per `spectrum` with the [ramp start](http://purl.obolibrary.org/obo/MS_1003450) and [ramp end](http://purl.obolibrary.org/obo/MS_1003451) values in this column, with `ion_mobility_type` set to the matching ramp start or ramp end term, using the [`MS:1000571|sum of spectra`](http://purl.obolibrary.org/obo/MS_1000571) combinator. If multiple ion mobility values are separately acquired per frame, then an ion mobility dimension [MUST]{class="must-chip"} instead be used in the [signal data](#spectrum-signal-data-spectra_dataparquet) and/or [peak data](#spectrum-peak-data-spectra_peaksparquet).
- **`ion_mobility_type`** (CURIE string) - optional; a child of
  [`MS:1002892`](http://purl.obolibrary.org/obo/MS_1002892). See **`scan.ion_mobility_value`** for more details on ion mobility ramps.
- **`scan_windows`** (list) - the list of windows in the main axis (m/z array usually) that were acquired in this scan. This [SHOULD]{class="should-chip"} be an empty list if no window metadata was stored.
  - (group)
    - [`scan_window_lower_limit` (MS:1000501)](http://purl.obolibrary.org/obo/MS_1000501) (float32) - The lower m/z bound of a mass spectrometer scan window.
    - [`scan_window_upper_limit` (MS:1000500)](http://purl.obolibrary.org/obo/MS_1000500) (float32) - The upper m/z bound of a mass spectrometer scan window.
- **`position_x`** (`IMS:1000050`), **`position_y`** (`IMS:1000051`), **`position_z`**
  (`IMS:1000052`) (uint64) - the pixel position of this scan in an imaging archive. The
  [Imaging profile](../profiles/imaging.md#pixel-positions) requires `position_x` and `position_y`.
- [MAY]{class="may-chip"} supply children of
  [`MS:1000503`](http://purl.obolibrary.org/obo/MS_1000503) (scan attribute),
  [`MS:1000018`](http://purl.obolibrary.org/obo/MS_1000018) (scan direction,
  once), and [`MS:1000019`](http://purl.obolibrary.org/obo/MS_1000019) (scan law,
  once).
    - [`mass_resolution (MS:1000011)`](http://purl.obolibrary.org/obo/MS_1000011)
    - [`scan_rate (MS:1000015)`](http://purl.obolibrary.org/obo/MS_1000015)
    - [`zoom_scan (MS:1000497)`](http://purl.obolibrary.org/obo/MS_1000497)
    - [`dwell_time (MS:1000502)`](http://purl.obolibrary.org/obo/MS_1000502)
    - [`filter_string (MS:1000512)`](http://purl.obolibrary.org/obo/MS_1000512)
    - [`preset_scan_configuration (MS:1000616)`](http://purl.obolibrary.org/obo/MS_1000616)
    - [`mass_resolving_power (MS:1000800)`](http://purl.obolibrary.org/obo/MS_1000800)
    - [`analyzer_scan_offset (MS:1000803)`](http://purl.obolibrary.org/obo/MS_1000803)
    - [`elution_time (MS:1000826)`](http://purl.obolibrary.org/obo/MS_1000826)
    - [`interchannel_delay (MS:1000880)`](http://purl.obolibrary.org/obo/MS_1000880)
    - [`ion_injection_time (MS:1000927)`](http://purl.obolibrary.org/obo/MS_1000927)
    - [`source_offset_voltage (MS:1001879)`](http://purl.obolibrary.org/obo/MS_1001879)
    - [`first_column_elution_time (MS:1002082)`](http://purl.obolibrary.org/obo/MS_1002082)
    - [`second_column_elution_time (MS:1002083)`](http://purl.obolibrary.org/obo/MS_1002083)

## Spectrum precursor metadata - `spectra_metadata_precursors.parquet`

```json
{
  "name": "spectra_metadata_precursors.parquet",
  "entity_type": "spectrum",
  "data_kind": "precursors"
}
```

This table uses the [metadata table](../layouts/metadata-tables.md) layout.

The method of precursor-ion selection and activation. This table describes the spectrum its `source_index` references and *originates* from the
spectrum its `precursor_index` references. When higher MS*n* is done, the writer [MUST]{class="must-chip"} replicate the chain of selected ions from previous MS
levels using the same `source_index` but each previous MS level's `precursor_index`. If file does not contain the precursor spectrum, the
`precursor_index` [MUST]{class="must-chip"} be `null`. Precursors [SHOULD]{class="should-chip"} be stored in descending MS level order. The
[`MS:1000511|ms level`](http://purl.obolibrary.org/obo/MS_1000511) of the precursor spectrum [MAY]{class="may-chip"} be written in the precursor table,
see below.

![Selected ion to precursor linkage](../assets/img/precursor-linkage.svg)

- **`source_index`** (uint64) - the `spectrum.index` this precursor belongs to (foreign key).
- **`precursor_index`** (uint64) - the `spectrum.index` of the spectrum this spectrum was created from, the parent spectrum (foreign key). When this spectrum is not present in the current archive, this [MUST]{class="must-chip"} be `null`
- **`precursor_id`** (string) - the `id` of the spectrum referenced by `precursor_index`. If `precursor_index` is `null`, this may still be populated,
     but a [USI](https://www.psidev.info/usi) [SHOULD]{class="should-chip"} be used. For unpublished collections, use `USI000000` as the collection
     identifier with the `id` of a source file in `file_description.source_files`.
- **`isolation_window`** (group) - the isolation/selection window.
    - **`parameters`** (list) - controlled or uncontrolled parameters; see [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
    - [SHOULD]{class="should-chip"} supply children of [`MS:1000792`](http://purl.obolibrary.org/obo/MS_1000792) (isolation-window
      attribute) one or more times; promote to columns when available - e.g. isolation-window target m/z, lower offset, upper offset.
      If isolation window is absent or undefined, leave all columns `null`.
      A precursor row has an isolation window, and the CvMapping rules for it apply, when any column of its `isolation_window` group,
      `parameters` included, holds a value that is not `null`; an empty `parameters` list, or `false` in a boolean column whose
      [column mapping](../layouts/metadata-tables.md#column-mapping) sets `term_marker`, counts as `null`.
        - [`isolation_window_target` (MS:1000827)](http://purl.obolibrary.org/obo/MS_1000827)
        - [`isolation_window_lower_offset` (MS:1000828)](http://purl.obolibrary.org/obo/MS_1000828)
        - [`isolation_window_upper_offset` (MS:1000829)](http://purl.obolibrary.org/obo/MS_1000829)
- **`activation`** (group) - the activation/dissociation type and energy.
    - **`parameters`** (list) - controlled or uncontrolled parameters; see [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
    - [MAY]{class="may-chip"} supply children of [`MS:1000510`](http://purl.obolibrary.org/obo/MS_1000510) (precursor activation attribute).
        - [`collision_energy` (MS:1000045)](http://purl.obolibrary.org/obo/MS_1000045)
        - [`collision_energy_ramp_start` (MS:1002013)](http://purl.obolibrary.org/obo/MS_1002013)
        - [`collision_energy_ramp_end` (MS:1002014)](http://purl.obolibrary.org/obo/MS_1002014)
        - [`supplemental_collision_energy` (MS:1002680)](http://purl.obolibrary.org/obo/MS_1002680)
        - [`normalized_collision_energy` (MS:1000138)](http://purl.obolibrary.org/obo/MS_1000138)
        - [`percent_collision_energy_ramp_start` (MS:1002218)](http://purl.obolibrary.org/obo/MS_1002218)
        - [`percent_collision_energy_ramp_end` (MS:1002219)](http://purl.obolibrary.org/obo/MS_1002219)
        - [`activation_energy` (MS:1000509)](http://purl.obolibrary.org/obo/MS_1000509)
        - [`electron_beam_energy` (MS:1003410)](http://purl.obolibrary.org/obo/MS_1003410)
    - [MUST]{class="must-chip"} supply [`MS:1000044`](http://purl.obolibrary.org/obo/MS_1000044)
      (dissociation method) or a child, one or more times.
- [**`ms_level (MS:1000511)`**](http://purl.obolibrary.org/obo/MS_1000511) (unsigned integer, optional) - the MS level of the
    precursor spectrum. This [SHOULD]{class="should-chip"} be done if the `precursor_index` is `null` and [MAY]{class="may-chip"} be written otherwise.
    Of particular use when writing MSn for n > 2 and precursor may not be included in run.

## Spectrum selected ion metadata - `spectra_metadata_selected_ions.parquet`

```json
{
  "name": "spectra_metadata_selected_ions.parquet",
  "entity_type": "spectrum",
  "data_kind": "selected_ions"
}
```

This table uses the [metadata table](../layouts/metadata-tables.md) layout.

An ion isolated for dissociation. This table follows the same relationship as the [precursor table](#spectrum-precursor-metadata-spectra_metadata_precursorsparquet).
In addition, there [MAY]{class="may-chip"} be multiple selected ions from the same precursor selection with co-isolation. If this is
the case, writers [SHOULD]{class="should-chip"} write the `selected_ion_index` column to allow unique referencing to each selected ion.

- **`source_index`** (uint64) - the spectrum this selected ion belongs to
  (foreign key).
- **`precursor_index`** (uint64) - the spectrum the selected ion was created from
  (foreign key). This [MUST]{class="must-chip"} be `null` when the precursor spectrum is not included in the written file.
- **`selected_ion_index`** (uint64) - optional 0-based index value unique to this selected ion, increment by 1 per entry.
- **`ion_mobility_value`** (float64) / **`ion_mobility_type`** (CURIE string) - See the [`scan.ion_mobility_value`](#spectrum-scan-metadata-spectra_metadata_scansparquet) for details storing scalar values. If multiple ion mobility values are available for the selected ion that have been combined, but no ion mobility centroid is available as when a ramp has been used, report multiple `selected_ion` records, one for the ramp start and one for the ramp end.
- **`parameters`** (list) - controlled or uncontrolled parameters; see [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
- [MUST]{class="must-chip"} supply a child of
  [`MS:1000455`](http://purl.obolibrary.org/obo/MS_1000455) (ion selection attribute) one or more times - e.g. selected-ion m/z, charge state, intensity.
    - [`selected_ion_mz (MS:1000744)`](http://purl.obolibrary.org/obo/MS_1000744)
    - [`charge_state (MS:1000041)`](http://purl.obolibrary.org/obo/MS_1000041)
    - [`peak_intensity (MS:1000042)`](http://purl.obolibrary.org/obo/MS_1000042)


## Spectrum product selection metadata - `spectra_metadata_products.parquet`

```json
{
  "name": "spectra_metadata_products.parquet",
  "entity_type": "spectrum",
  "data_kind": "products"
}
```

This table uses the [metadata table](../layouts/metadata-tables.md) layout.

When describing selected reaction monitoring (SRM) or multiple reaction monitoring (MRM) experiments, each product ion is isolated separately
with a different isolation window. This table is usually empty or absent. For SRM or MRM acquisitions, the precursor isolation window and
selected ion describe Q1 and the product isolation window describe Q3.

- **`source_index`** (uint64) - the spectrum this product belongs to (foreign key).
- **`precursor_index`** (uint64) - the precursor this product belongs to (foreign key).
- **`product_index`** (uint64) - the ascending 0-based index, incrementing by 1 per entry. This number uniquely identifies each product ion selection across all rows.
- **`isolation_window`** (group) - the isolation/selection window for this product ion, like the Q3 transmission window on a triple-quadrupole instrument.
    - **`parameters`** (list) - controlled or uncontrolled parameters; see [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
    - [MAY]{class="may-chip"} supply children of
      [`MS:1000792`](http://purl.obolibrary.org/obo/MS_1000792) (isolation-window
      attribute) one or more times; promote to columns when available - e.g.
      isolation-window target m/z, lower offset, upper offset.
        - [`isolation_window_target` (MS:1000827)](http://purl.obolibrary.org/obo/MS_1000827)
        - [`isolation_window_lower_offset` (MS:1000828)](http://purl.obolibrary.org/obo/MS_1000828)
        - [`isolation_window_upper_offset` (MS:1000829)](http://purl.obolibrary.org/obo/MS_1000829)
- **`parameters`** (list) - controlled or uncontrolled parameters; see
  [the parameters list](../layouts/metadata-tables.md#the-parameters-list).
