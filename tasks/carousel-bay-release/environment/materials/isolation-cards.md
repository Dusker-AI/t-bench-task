# Current shift isolation cards

The commissioning records identify where a circuit is landed. A maintenance desk can temporarily prohibit transfer through an individual physical pin. The window's `isolation_card` in `shift.json` is the signed scan that applies to that carousel and window. If the window has no card, the temporary isolates are clear. A card expires at the end of its window.

Read the housing relative to its three locator marks. The **blue square** is the datum corner above J01. The **green diamond** is the other end of that upper edge. The **rust round stud** is on the lower edge under the diamond. The two collar rows lie a quarter and three quarters of the way between those edges. The six columns fill the long dimension between the square and diamond, centered in six equal divisions. Starting at the square end, the row nearer the square and diamond is J01, J03, J05, J07, J09, J11. The other row is J02, J04, J06, J08, J10, J12. Scans can be turned, shown from the reverse side, or photographed a little off axis.

Maintenance records a live isolation with an X through the **center of that collar**. An inspection slash is one diagonal and carries no restriction. A thin printed collar ring and its alignment ticks are part of the form. If the clerk **circles the entire collar outside its printed ring**, the original X has been cancelled and the pin is available. The clerk can draw a tight circle or a wider loop around that one collar. A cancellation line can have up to roughly a quarter of its circumference open. Stray short arc marks around the perimeter are old witness marks. A cancelled X remains visible inside its cancellation circle.

Most of the cards are pale paper with dark marks. A dark reusable plate carries pale chalk instead. Read the mark against the local collar field. The three colored locators retain their meaning on either medium.

Check the pin reached by the actual route after the commissioning closeout. Multiple pins can serve the same bay. Isolating one pin prevents transfer through that pin for this window. A load through that pin still consumes a cycle, leaving the tote open.

`planner.geometry.collar_patches(path)` is a starter helper for transforming the scan. It returns a dictionary keyed by physical pin, with a centered grayscale NumPy image for each collar. It preserves the original ink contrast and leaves reading the marks to the planner.
