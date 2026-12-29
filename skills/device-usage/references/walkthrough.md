# Screen coverage and input diagnostics

Before diagnosing, complete the input matrix from [control.md](control.md): Apple capability, expressibility through the current API, and the result actually verified. After a repeated no-op, compare the same input in another container; changing channels must answer a specific question. Repeatedly overshooting the middle indicates the current method's precision limit: stop trying ever-shorter drags and choose a check that distinguishes possible causes.

For a long screen, select a container and visible anchors. Move downward with overlap, confirm the end through its content, then check the reverse direction. Gesture counts and tool success do not prove coverage. If a drag skips intermediate fields, record partial coverage and use a more controllable method.

In a grid, cover both columns; in a carousel, cover every card and horizontal boundary separately from the vertical end of the page. Verify a carousel with a sequence of stable frames sharing an adjacent element; the first and last frames do not prove coverage of the middle. For auto-advance stories, record the slides actually seen and any omissions; time spent writing documentation is not content observation. Reviewing a template and auditing all content are different coverage levels.

| Symptom | Action |
| --- | --- |
| Hub: wheel scrolling does not move a long screen | Test a touch drag within the content and a reverse drag |
| Hub: live display, but app clicks and system Home are no-ops | Check [total Hub input failure](control.md#hub-total-input-failure) before further scroll attempts |
| Mirroring: two scroll no-ops after a sheet | Check the overlay/edge; Home → App Switcher → the same card; perform a control scroll |
| AX has not changed | Inspect the iPhone image |
| Text has not appeared | Confirm focus; test a single key instead of blindly repeating typeText |
| Mirroring reports that the iPhone is in use | The owner locks the phone; then check the connection |
| Hub shows a lock screen / app restriction | The owner performs the required standard action; record the blocker |
| CUA reports that the Mac is locked | The owner unlocks the Mac; obtain a fresh frame, then repeat the same failed control action |
