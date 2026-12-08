import { useCallback, useEffect, useState } from "react";
import { beginLogin, finishLoginFromCallback, isLoggedIn, logout } from "./cognito";

export function useAuth() {
  const [authError, setAuthError] = useState("");
  const [loggedIn, setLoggedIn] = useState(isLoggedIn);

  useEffect(() => {
    let active = true;
    void finishLoginFromCallback()
      .then(() => {
        if (active) setLoggedIn(isLoggedIn());
      })
      .catch(() => { if (active) setAuthError("로그인을 완료하지 못했어요. 다시 로그인하거나 게스트로 이용해주세요."); });
    return () => {
      active = false;
    };
  }, []);

  const handleAuth = useCallback(async () => {
    if (isLoggedIn()) {
      logout();
      return;
    }
    try {
      if (!await beginLogin()) setAuthError("현재는 게스트로 이용할 수 있어요. 로그인 연결을 준비하고 있습니다.");
    } catch { setAuthError("로그인 연결에 실패했어요. 다시 시도하거나 게스트로 이용해주세요."); }
  }, []);

  const continueAsGuest = () => {
    sessionStorage.removeItem("campusFitAccessToken");
    sessionStorage.removeItem("campusFitIdToken");
    sessionStorage.removeItem("campusFitPkceVerifier");
    setLoggedIn(false); setAuthError("");
  };
  return { loggedIn, handleAuth, authError, continueAsGuest };
}
