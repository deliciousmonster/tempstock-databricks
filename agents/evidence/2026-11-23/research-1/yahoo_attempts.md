# XLU Yahoo pull, 2026-11-23 (MST)

The approved single pull of XLU daily history never received a response. Every attempt failed at
the TLS handshake, before any HTTP exchange, so no body exists and nothing was pulled.

- 08:51 `curl` to query1.finance.yahoo.com/v8/finance/chart/XLU (period1 1998-12-01, interval 1d), in the sandbox: `curl: (35) LibreSSL SSL_connect: SSL_ERROR_SYSCALL`.
- 08:52 same, retried once: same error.
- 08:52 same URL through Python urllib: `SSL: UNEXPECTED_EOF_WHILE_READING`.
- 08:53 same `curl` with the sandbox off: same error 35.
- 08:53 query2.finance.yahoo.com, same path: same error 35. DNS resolves (209.73.190.11/.12).

data.sec.gov answered 200 from the same Mac in the same minutes, so the block is particular to
Yahoo's hosts from this network. Families A and B need XLU and did not run.
