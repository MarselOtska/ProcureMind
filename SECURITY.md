# Security boundary

This is a single-user local demonstration. Use only the bundled synthetic fixtures on a trusted machine. Do not expose either port, ingest sensitive invoices or process untrusted PDFs. The parser runs in-process without resource isolation. The 2 MB request limit is not a decompression limit.

Both services bind to loopback. CAP exposes read-only synthetic entities. The API checks browser origins, validates order IDs and restricts decisions to three nonfinancial actions. No mail, payment or ERP write tool exists. Review notes and extracted records are stored unencrypted in reviews.db and accessible to local clients. There is no identity provider, tenant boundary, tamper-proof audit storage or automatic retention policy. Stop the application and remove that file to clear local demo history.

Report issues privately to the creator via the contact listed on the GitHub profile. Never include invoices, credentials or customer information in public issues.
