function readCsrfCookie() {
  const prefix = "csrftoken=";
  const cookie = document.cookie.split(";").map((part) => part.trim())
    .find((part) => part.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : null;
}

export async function postJson(path, body) {
  const url = new URL(path, window.location.origin);
  if (url.origin !== window.location.origin) {
    throw new Error("The request must stay on this site.");
  }

  let token = readCsrfCookie();
  if (!token) {
    const response = await fetch("/djangoapp/csrf", {
      credentials: "same-origin",
      cache: "no-store",
    });
    token = response.ok ? readCsrfCookie() : null;
    if (!token) {
      throw new Error("Could not initialize the session. Check that cookies are enabled.");
    }
  }

  return fetch(url, {
    method: "POST",
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token,
    },
    body: JSON.stringify(body),
  });
}
