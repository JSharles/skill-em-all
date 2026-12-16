# Session log, acme, 16 Dec

- Renamed `bookingSvc` to `bookingService` everywhere.
- Fixed the off-by-one in the calendar week view.
- Login: we compared keeping email + password, magic links by email, and Google sign-in. We chose magic links: space owners forget passwords, there is no password reset flow to build, and Google sign-in would force every coworker to have a Google account. Jean-Charles decided.
- Made the "Book" button a bit darker (#B00D27) on hover, just for now.
- Bumped vitest to 3.2.
- Pricing: we talked about adding an annual plan but did not decide anything, to discuss with the first customers.
