/* Abundant Corner dashboard service worker — Web Push only.
   Shows a notification when the collector reports a new visitor,
   even when the dashboard tab is closed. Tapping the notification
   opens (or focuses) the dashboard. No caching, no other behaviour. */
self.addEventListener("push", function (event) {
  var data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) {}
  var title = data.title || "New visitor on your website";
  var body = data.body || "Someone just arrived on your website.";
  event.waitUntil(
    self.registration.showNotification(title, {
      body: body,
      tag: "ac-visitor",
      renotify: false
    })
  );
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (list) {
      for (var i = 0; i < list.length; i++) {
        if (list[i].url.indexOf("/dashboard") !== -1) return list[i].focus();
      }
      if (self.clients.openWindow) return self.clients.openWindow("/dashboard/");
    })
  );
});
