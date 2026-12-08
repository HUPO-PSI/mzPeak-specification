<section class="json-schema-section" markdown>
# mzPeak metadata MS run

The JSON format of the run-level metadata section, analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#run](https://peptideatlas.org/tmp/mzML1.1.0.html#run)

## Use cases

The `run` object stores metadata describing the data acquisition process itself that does not live anywhere else, such as `start_time`
describing when the acquisition run physically started. Other parts of this object provide default context for the described data, such
as `default_data_processing_id` and `default_instrument_configuration_id`.

### Complete or partial runs

When storing a single instrument run, this object [SHOULD]{class="should-chip"} be populated with as much information as possible.
- `default_instrument_configuration_id`
- `default_source_file_id`
- `start_time`
- `default_data_processing_id`

The more information that can be passed on, the less information is lost when the data are accessed later. When storing a subset of a single run, all the relevant
metadata from the full run still applies. The `data_processing_method_list` entries [SHOULD]{class="should-chip"} be updated to describe the subsetting process itself.



<section class="json-type-section" markdown>
**Type:** `object`

## Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `parameters` | `array` of [`param`](param.md) | No | Parameters describing the run not otherwise covered by the attributes. |
| `id` | `string` | Yes | A unique identifier for the run. An mzPeak archive [MUST]{class=must-chip} describe exactly one run. |
| `default_data_processing_id` | `string` | Yes | The default data processing identifier, as drawn from [`data_processing_method_list`](../data_processing/) [data_processing.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/data_processing.json) |
| `default_instrument_configuration_id` | `integer` | Yes | The default instrument configuration, as drawn from [`instrument_configuration_list`](../instrument_configuration/) [instrument_configuration.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/instrument_configuration.json) |
| `default_source_file_id` | `string` | Yes | The default source file the content references, as drawn from [`file_description.source_files`](../file_description/) [file_description.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/file_description.json) |
| `start_time` | `string` or `null` | No | The time that data acquisition started, encoded in an RFC 3339 format [https://datatracker.ietf.org/doc/html/rfc3339](https://datatracker.ietf.org/doc/html/rfc3339) . The value [MUST]{class=must-chip} include a UTC offset (`Z` for UTC), as RFC 3339 requires. |

## Property Details

**`id`** - `string` *(required)*

A unique identifier for the run. An mzPeak archive [MUST]{class=must-chip} describe exactly one run.

*Key Space*: <span id="key-space-run">run</span>

**`default_data_processing_id`** - `string` *(required)*

The default data processing identifier, as drawn from [`data_processing_method_list`](../data_processing/) [data_processing.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/data_processing.json)

*References Key*: data_processing_method

**`default_instrument_configuration_id`** - `integer` *(required)*

The default instrument configuration, as drawn from [`instrument_configuration_list`](../instrument_configuration/) [instrument_configuration.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/instrument_configuration.json)

*References Key*: instrument_configuration

**`default_source_file_id`** - `string` *(required)*

The default source file the content references, as drawn from [`file_description.source_files`](../file_description/) [file_description.json](https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/file_description.json)

*References Key*: source_file

**`start_time`** - `string` or `null` *(optional)*

The time that data acquisition started, encoded in an RFC 3339 format [https://datatracker.ietf.org/doc/html/rfc3339](https://datatracker.ietf.org/doc/html/rfc3339) . The value [MUST]{class=must-chip} include a UTC offset (`Z` for UTC), as RFC 3339 requires.

*Examples:* `"2005-07-20T19:44:22Z"`, `null`

</section>
</section>