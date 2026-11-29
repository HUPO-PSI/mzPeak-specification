## Use cases

### Listing summary information about the *type* of measures in the file

The `file_description.contents` array [MUST]{class=must-chip} contain at least one descendant of [MS:1000524|data file content](http://purl.obolibrary.org/obo/MS_1000524). This includes spectrum types (e.g. [MS:1000579|MS1 spectrum](http://purl.obolibrary.org/obo/MS_1000579), [MS:1000580|MSn spectrum](http://purl.obolibrary.org/obo/MS_1000580), [MS:1000805|emission spectrum](http://purl.obolibrary.org/obo/MS_1000805), etc.), chromatogram types, polarity, and modifiers like children of [MS:1000525|spectrum representation](http://purl.obolibrary.org/obo/MS_1000525).

This may also cover acquisition methods [MS:1003213|mass spectrometry acquisition method](http://purl.obolibrary.org/obo/MS_1003213) which writers can use to signal strategies for downstream tools.

### Enumerating source files for provenance tracking

The `file_description.source_files` array of [`source_file`](#source_file) lists all of the component files that were used to build this file. For many run formats, that would be a single file, or it might be many files for instruments that write directories like [MS:1001509|Agilent MassHunter format](http://purl.obolibrary.org/obo/MS_1001509) or that use an anchor file like [MS:1000562|ABI WIFF format](http://purl.obolibrary.org/obo/MS_1000562). Each file's checksum [SHOULD]{class="should-chip"} be recorded so that it is possible to verify that all input files are the same for equivalent reconstruction. As in mzML, these source file checksums [MAY]{class="may-chip"} be any term derived from [MS:1000561|data file checksum type](http://purl.obolibrary.org/obo/MS_1000561) (MD5, SHA-1, SHA-256). The file index's entries separately use SHA-512 as dictated by this specification.

If writing simulated data and there is no instrument-derived source file, the writer [SHOULD]{class=should-chip} treat the parameters of the simulator as the source file
with file format [`MS:1000740|parameter file`](http://purl.obolibrary.org/obo/MS_1000740). Hashing all the source parameters and the program version can then
be used to recognize simulations using equivalent starting conditions. This also allows simulated data to encode a [`MS:1000767|native spectrum identifier format`](http://purl.obolibrary.org/obo/MS_1000767) if appropriate.

When converting derived files, they [SHOULD]{class="should-chip"} be included in the list as additional source files. a derived file is any intermediate
file that the raw data was converted into before being converted into a different format, e.g. in `small.RAW` -> `small.mzML` -> `small.mzPeak`,
`small.mzML` is a derived file, converted from `small.RAW`. It should be tracked in `file_description.source_files` when converting `small.mzML` to
mzPeak. This allows validators who have all three files to confirm that the full chain of files are present.

This "provenance" chain is not cryptographically verified. It is not covered by [Provenance and Signing](../schemas/provenance.md) as these files
are not part of the mzPeak archive.
