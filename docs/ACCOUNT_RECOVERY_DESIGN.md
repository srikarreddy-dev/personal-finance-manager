# Account recovery design — not enabled

Password changes require a valid session, the current password, and a new password. New tokens carry a server-keyed credential binding derived from the password hash; changing that hash revokes previously issued tokens on subsequent authenticated requests. Deploying the new token format deliberately invalidates old tokens, so existing users must sign in again. In-flight operations already authorized before a change cannot be recalled. No database migration is needed for password changes.

Self-service forgotten-password recovery is NOT implemented, because registration does not currently verify ownership of the email address. Never let someone reset an account using just its email address or security questions.

Before enabling recovery:
1. Verify email ownership with a separate expiring one-use challenge and a trusted HTTPS origin. Keep verification and reset tokens separate.
2. Store only hashes of cryptographically random reset tokens; bind to user, purpose, expiry and consumed state. Use row locks and a single transaction to consume a reset token and change the password; revoke all old tokens using credential binding.
3. Always return a generic reset-request response regardless of account existence. Rate-limit by account, trusted network identity and global delivery budget; cap retry and email volumes.
4. Deliver only through an authorized provider configured by the owner, with a verified sender and a fixed allowlisted reset-link origin. No secret, token or password in logs. No automatic sign-in following reset.
5. Add expiry, replay, simultaneous redemption, enumeration, delivery failure, ownership and revocation tests; document incident response and account recovery support. Require a reviewed migration and staging-only verification before enabling.

No email service, recovery endpoint, or paid infrastructure has been provisioned. The next decision is provider and ownership verification, not an insecure temporary reset.
