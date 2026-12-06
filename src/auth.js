const config = window.CAMPUS_FIT_CONFIG || {};
const encoder = new TextEncoder();

function base64Url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export async function beginLogin() {
  if (!config.cognitoDomain || !config.cognitoClientId) return false;
  const verifier = base64Url(crypto.getRandomValues(new Uint8Array(32)));
  const challenge = base64Url(await crypto.subtle.digest("SHA-256", encoder.encode(verifier)));
  sessionStorage.setItem("campusFitPkceVerifier", verifier);
  const params = new URLSearchParams({
    client_id: config.cognitoClientId,
    response_type: "code",
    scope: "openid email profile",
    redirect_uri: config.cognitoRedirectUri || `${location.origin}/app/`,
    code_challenge_method: "S256",
    code_challenge: challenge
  });
  location.assign(`${config.cognitoDomain.replace(/\/$/, "")}/oauth2/authorize?${params}`);
  return true;
}

export async function finishLoginFromCallback() {
  const code = new URLSearchParams(location.search).get("code");
  const verifier = sessionStorage.getItem("campusFitPkceVerifier");
  if (!code || !verifier || !config.cognitoDomain) return false;
  const body = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: config.cognitoClientId,
    code,
    redirect_uri: config.cognitoRedirectUri || `${location.origin}/app/`,
    code_verifier: verifier
  });
  const response = await fetch(`${config.cognitoDomain.replace(/\/$/, "")}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body
  });
  if (!response.ok) throw new Error("로그인 토큰 교환에 실패했습니다.");
  const tokens = await response.json();
  sessionStorage.setItem("campusFitAccessToken", tokens.access_token);
  sessionStorage.setItem("campusFitIdToken", tokens.id_token);
  sessionStorage.removeItem("campusFitPkceVerifier");
  history.replaceState({}, "", "/app/");
  return true;
}

export function isLoggedIn() {
  return Boolean(sessionStorage.getItem("campusFitAccessToken"));
}

export function logout() {
  sessionStorage.removeItem("campusFitAccessToken");
  sessionStorage.removeItem("campusFitIdToken");
  location.reload();
}
