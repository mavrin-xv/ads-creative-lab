# Verify the browser side

Run these on the live thank-you page with a real test order.

1. **Old rules off.** In Events Manager, list every way a purchase can be created: the pixel code, partner integrations, and any codeless or URL-rule events made in the past. A rule that fires "Purchase" on any page with "order" in the URL will double count. Turn off every source you do not mean to use.
2. **The pixel really loaded.** In the browser console, `typeof fbq.callMethod === 'function'` should be true, and `fbq.queue` should not keep growing. A stub that exists but never loaded the library still answers `fbq.loaded` and proves nothing.
3. **Content security policy.** If the site sets one, it must allow the pixel script host (`connect.facebook.net`) and its endpoint. A blocked script fails silently.
4. **The network panel can lie.** The pixel may send with `navigator.sendBeacon`, which some devtools views hide or show as cancelled. Use Test Events in Events Manager as the truth.
5. **Test Events with the real code.** Send one browser and one server event with the same `event_id`. Both should appear, marked as deduplicated.
6. **Log the server result.** Your backend records each CAPI response (status, `events_received`, any error) next to the order, so a silent failure shows up in your logs before it shows up in your ad results.
