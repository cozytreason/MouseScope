# Security

MouseScope runs locally, makes no network connections and needs no admin rights. It only reads mouse input that Windows shares with apps through the standard Raw Input interface, and only between **Start** and **Stop**. It never reads the keyboard and never sends anything to a mouse.

If you find a security problem (for example, a way MouseScope could record input outside a test, capture the keyboard, or load untrusted code), please **don't open a public issue**. Use GitHub's **[private vulnerability reporting](https://github.com/cozytreason/MouseScope/security/advisories/new)** instead.

Only the latest release is supported with fixes.
