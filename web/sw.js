// Only an offline notice. Never cache data, application responses or identity.
self.addEventListener("fetch", (event) => {
  if (
    event.request.mode === "navigate" &&
    new URL(event.request.url).origin === self.location.origin
  ) {
    event.respondWith(
      fetch(event.request).catch(
        () =>
          new Response(
            '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>SirBusiness</title><main style="font:18px system-ui;margin:12%;color:#34453c"><h1>SirBusiness</h1><p>Start SirBusiness on this computer to reconnect. No financial data is cached.</p><p dir="rtl" lang="ar">شغّل سيربزنس على هذا الجهاز للاتصال مجدداً. لم تُخزّن البيانات المالية مؤقتاً.</p><a href="/">Retry · إعادة المحاولة</a></main>',
            {
              headers: {
                "Content-Type": "text/html; charset=utf-8",
                "Cache-Control": "no-store",
              },
            },
          ),
      ),
    );
  }
});
