# Mail

- SMTP settings are environment variables with the prefix of the app: `SMTP_HOST` or `SMTP_ADDR`, user, password, TLS and `SMTP_FROM`.
- `SMTP_FROM` accepts `Name <address>`: `MYAPP_SMTP_FROM="My App <no-reply@example.com>"`. A mail program then shows the name of the product, not `no-reply`.
- Without a name in `SMTP_FROM`, the app uses the name of the product.
- The name goes only into the header `From`. The envelope keeps the plain address.
