<header>
    <div style="display: flex">
        <div style="flex: 3; font-weight: 900;">
            mzPeak, a next-generation mass spectrometry data storage format
        </div>
    </div>
</header>

<section id="cover-author-block" style="text-align: right">
    <b>Authors</b>
    <div>
        Joshua A. Klein
    </div>
    <div>
        Tim Van Den Bossche, Ghent University
    </div>
    <div>
        Samuel Wein, Institute for Bioinformatics and Medical Informatics, University of Tübingen
    </div>
    <div>
        Oliver Kohlbacher, Applied Bioinformatics, Dept. of Computer Science, University of Tübingen
    </div>
</section>

<section id="cover-title-block">
    <div>
    PSI Recommendation
    </div>
    <div>
    PSI Mass Spectrometry Proteomics and Informatics Working Groups
    </div>
    <div>Status: DRAFT</div>
    <div style="text-align: center; margin: 2.5em 0; font-weight: 900;">
        mzPeak, a next-generation mass spectrometry data storage format
    </div>
</section>

<section>
<div style="text-decoration: underline;margin: 0.5em 0">Status of This Document</div>
This document provides information to the Proteomics community on the mzPeak mass spectrometry data file format.
Distribution is unlimited.
</section>

<section>
    Version: Draft 8 of Version 0.9
</section>

{% if config.copyright %}
<section>
    <h4>Trademark</h4>
    <div>
        {{config.copyright}}
    </div>
</section>
{% endif %}

<section>
<h4>Abstract</h4>
The Human Proteome Organisation (HUPO) Proteomics Standards Initiative (PSI) defines community
standards for data representation in proteomics to facilitate data comparison, exchange and
verification. mzPeak is an open, next-generation file format for mass spectrometry data.
Advances in MS instrumentation including higher resolution, faster scan rates,
greater sensitivity, and the growing use of ion mobility and imaging, have sharply
increased the volume and dimensionality of the data produced in proteomics,
metabolomics, glycomics, and lipidomics. Established open formats such as mzML and imzML
increasingly struggle with the resulting file sizes, data-access patterns, and
metadata demands, while vendor-specific formats offer faster access at the cost
of interoperability and long-term archival stability. mzPeak proposes to address
these issues using modern, stable technologies and a shared metadata model. Example
files are available at <a href="https://mzpeak.org">mzpeak.org</a>.
</section>
