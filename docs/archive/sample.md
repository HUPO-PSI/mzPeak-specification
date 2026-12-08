<section class="json-schema-section" markdown>
# mzPeak metadata sample list

The JSON format of the sample list. Multiple samples can be present in a single run in scenarios like multiplexing or pooling.

## Describing individual samples

When the sample or samples included in the MS run are described in the data file itself, it becomes possible to trace what a
data file was for, and possibly which study it came from. This makes it possible for laboratory information
management systems (LIMS) to more effectively index files and for repositories to be able to supply more detailed information
when searching for a dataset. This also ensures that these details move *with* the raw data and do not get scattered between
lab notebooks, spread sheets, or unrecorded calculations that generally do not follow the MS data beyond the person doing the
data acquisition or analysis.

All samples in the sample list belong to the mzPeak file's run. Samples not part of this run [MUST NOT]{class=must-chip} be included in the
sample list.

Common properties to record:

- [`MS:1000001|sample number`](http://purl.obolibrary.org/obo/MS_1000001)
- [`MS:1000004|sample mass`](http://purl.obolibrary.org/obo/MS_1000004)
- [`MS:1000005|sample volume`](http://purl.obolibrary.org/obo/MS_1000005)
- [`MS:1000006|sample concentration`](http://purl.obolibrary.org/obo/MS_1000006)
- [`MS:1000053|sample batch`](http://purl.obolibrary.org/obo/MS_1000053)
- Children of [`MS:1000003|sample state`](http://purl.obolibrary.org/obo/MS_1000003)

The [`MS:1000002|sample name`](http://purl.obolibrary.org/obo/MS_1000002) is structurally encoded in the JSON `sample.name` property.

It is also useful to record if a sample was labeled/tagged (a child of [`MS:1002602|sample label`](http://purl.obolibrary.org/obo/MS_1002602))
or not ([`MS:1002038|label free sample`](http://purl.obolibrary.org/obo/MS_1002038)), and if so, what the associated channel was.

Additionally, if the [Experimental Factor Ontology (EFO)](https://www.ebi.ac.uk/ols4/ontologies/efo) is used, a wide
range of properties like taxonomy, tissue type, and more are defined. This overlaps with SDRF as described below.

### Relationship with SDRF

A [Sample and Data Relationship Format (SDRF)](https://www.psidev.info/sdrf-sample-data-relationship-format) (guidelines at [https://sdrf.quantms.org)](https://sdrf.quantms.org))
file may be embedded directly in an mzPeak archive as a file. This allows the entire experimental design, as defined by the
data producer or in-so-far as was known at the time the data were deposited to be shared with new users. Embedding the complete file provides the
reader with broader context on the experimental design and relationship with other data files. This makes the dataset
discoverable, and may maintain FAIR linkage when the file is downloaded in isolation. When an SDRF file is embedded in an mzPeak
archive, it should appear in the file index with a `data_kind` of `sdrf` and an `entity_type` of `other`.

When an `sdrf` member is present, each `sample.name` [SHOULD]{class=should-chip} equal the value of the SDRF column source name in the rows that describe this run.
When feasible, it should also be possible to extract sample characteristics and factor values from the SDRF to populate the `sample.parameters`.


<section class="json-type-section" markdown>
**Type:** `array`
**Items:** [`sample`](#sample)

</section>
---

## Definitions

<section class="json-def-section" markdown>
### sample
<a name="sample"></a>

A description (one) of the samples used to generate this dataset. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#sample.](https://peptideatlas.org/tmp/mzML1.1.0.html#sample.)

**Type:** `object`

#### Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `id` | `string` | Yes | A unique identifier for this sample amongst all samples in the file. |
| `name` | `string` | No | A human-readable name for this sample that might be easier to recognize. |
| `parameters` | `array` of [`param`](param.md) | Yes | Additional parameters describing this sample. |

#### Property Details

**`id`** - `string` *(required)*

A unique identifier for this sample amongst all samples in the file.

*Key Space*: <span id="key-space-sample">sample</span>

</section>
---

</section>