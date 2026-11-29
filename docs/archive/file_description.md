# mzPeak metadata file description

The JSON format of the file description section

## Use cases

### Listing summary information about the *type* of measures in the file

The `file_description.contents` array [MUST]{class=must-chip} contain at least one descendant of [MS:1000524|data file content](http://purl.obolibrary.org/obo/MS_1000524). This includes spectrum types (e.g. [MS:1000579|MS1 spectrum](http://purl.obolibrary.org/obo/MS_1000579), [MS:1000580|MSn spectrum](http://purl.obolibrary.org/obo/MS_1000580), [MS:1000805|emission spectrum](http://purl.obolibrary.org/obo/MS_1000805), etc.), chromatogram types, polarity, and modifiers like children of [MS:1000525|spectrum representation](http://purl.obolibrary.org/obo/MS_1000525).

This may also cover acquisition methods [MS:1003213|mass spectrometry acquisition method](http://purl.obolibrary.org/obo/MS_1003213) which writers can use to signal strategies for downstream tools.

### Enumerating source files for provenance tracking

The `file_description.source_files` array of [`source_file`](#source_file) lists all of the component files that were used to build this file. For many run formats, that would be a single file, or it might be many files for instruments that write directories like [MS:1001509|Agilent MassHunter format](http://purl.obolibrary.org/obo/MS_1001509) or that use an anchor file like [MS:1000562|ABI WIFF format](http://purl.obolibrary.org/obo/MS_1000562). Each file's checksum [SHOULD]{class="should-chip"} be recorded so that it is possible to verify that all input files are the same for equivalent reconstruction. As in mzML, these source file checksums [MAY]{class="may-chip"} be any term derived from [MS:1000561|data file checksum type](http://purl.obolibrary.org/obo/MS_1000561) (MD5, SHA-1, SHA-256). The file index's entries separately use SHA-512 as dictated by this specification.

When converting derived files, they [SHOULD]{class="should-chip"} be included in the list as additional source files. a derived file is any intermediate
file that the raw data was converted into before being converted into a different format, e.g. in `small.RAW` -> `small.mzML` -> `small.mzPeak`,
`small.mzML` is a derived file, converted from `small.RAW`. It should be tracked in `file_description.source_files` when converting `small.mzML` to
mzPeak. This allows validators who have all three files to confirm that the full chain of files are present.

This "provenance" chain is not cryptographically verified. It is not covered by [Provenance and Signing](../schemas/provenance.md) as these files
are not part of the mzPeak archive.


**Type:** `object`

## Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `contents` | `array` of [`param`](param.md) | Yes | Parameters describing the contents of the file, such as types of spectra. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#fileContent](https://peptideatlas.org/tmp/mzML1.1.0.html#fileContent) |
| `source_files` | `array` of [`source_file`](#source_file) | Yes | List of all files used as data sources for this mzPeak file. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFileList](https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFileList) |
| `contacts` | `array` of [`contact`](#contact) | No | Persons or entities responsible for the data contained here. |

## Property Details

**`contents`** - `array` of [`param`](param.md) *(required)*

Parameters describing the contents of the file, such as types of spectra. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#fileContent](https://peptideatlas.org/tmp/mzML1.1.0.html#fileContent)

**`source_files`** - `array` of [`source_file`](#source_file) *(required)*

List of all files used as data sources for this mzPeak file. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFileList](https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFileList)

**`contacts`** - `array` of [`contact`](#contact) *(optional)*

Persons or entities responsible for the data contained here.

---

## Definitions

### source_file
<a name="source_file"></a>

A data file that was read in order to produce this mzPeak file. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFile](https://peptideatlas.org/tmp/mzML1.1.0.html#sourceFile)

**Type:** `object`

#### Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `id` | `string` | Yes | A unique identifier for this source file amongst all source files in this file. |
| `name` | `string` | Yes | The name of the source file, not including parent directory |
| `location` | `string` | Yes | The URI of the directory that contains the source file. This includes file:// protocol for local files as well as those accessed over file system mount points and UNC paths. |
| `parameters` | `array` of [`param`](param.md) | Yes | Additional parameters describing this source file, like checksums, nativeID format, or file format |

#### Property Details

**`id`** - `string` *(required)*

A unique identifier for this source file amongst all source files in this file.

**`name`** - `string` *(required)*

The name of the source file, not including parent directory

**`location`** - `string` *(required)*

The URI of the directory that contains the source file. This includes file:// protocol for local files as well as those accessed over file system mount points and UNC paths.

**`parameters`** - `array` of [`param`](param.md) *(required)*

Additional parameters describing this source file, like checksums, nativeID format, or file format

---

### contact
<a name="contact"></a>

A person or entity that is responsible for some portion of the data or processing that resulted in this archive. Analogous to [https://peptideatlas.org/tmp/mzML1.1.0.html#contact](https://peptideatlas.org/tmp/mzML1.1.0.html#contact)

**Type:** `object`

#### Properties

| Property | Type | Required | Description |
|----------|------|:--------:|-------------|
| `parameters` | `array` of [`param`](param.md) | Yes | Parameters describing the contact, such as name, organization, email, website, or address. [MUST]{class=must-chip} contain a descendant of [`MS:1000585|contact attribute`](http://purl.obolibrary.org/obo/MS_1000585) one or more times. |

#### Property Details

**`parameters`** - `array` of [`param`](param.md) *(required)*

Parameters describing the contact, such as name, organization, email, website, or address. [MUST]{class=must-chip} contain a descendant of [`MS:1000585|contact attribute`](http://purl.obolibrary.org/obo/MS_1000585) one or more times.

---
