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

