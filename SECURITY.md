# Security policy

Security fixes are handled on the default branch and released for the current minor version. Use the latest release when testing a fix.

Report suspected vulnerabilities privately through [GitHub Security Advisories](https://github.com/ahmershahdev/closureimpact/security/advisories/new). Include the affected version and a short impact description. Keep access tokens, credentials, private market data, and personal information out of the report. Use synthetic files when a sample is necessary.

The maintainer will review valid reports and coordinate disclosure with the reporter before making details public.

## Upload and browser safeguards

The explorer accepts only UTF-8 `date,volume` CSVs and gzip-compressed `.csv.gz` variants.
Files can be up to 256 KiB in transit and 512 KiB after decompression. The parser checks the
header, row shape, date format, and finite nonnegative volumes. The estimate reads the
validated bytes in memory. Uploaded bytes and derived results are excluded from the shared
Streamlit cache.

The Docker preview routes uploads through ClamAV and rejects them if the scanner flags the
file or cannot complete the scan. A direct Streamlit run uses the same schema and size checks
and can connect to a trusted scanner via `CLOSUREIMPACT_CLAMD_HOST`. The local browser review
uses a harmless antivirus test signature and synthetic CSVs.

Nginx limits request rates and concurrent requests. Streamlit’s XSRF protection remains
enabled. The gateway separates cacheable public assets from the explorer’s session traffic.
The runtime works with files and in-memory data frames, so uploaded values do not enter a SQL
or PDO query path.

Run the [local verification workflow](docs/verification.md) to check the implemented controls.
