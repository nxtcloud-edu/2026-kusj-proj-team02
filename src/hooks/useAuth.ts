import { useCallback, useEffect, useState } from "react";
import { beginLogin, finishLoginFromCallback, isLoggedIn, logout } from "../services/auth";

export function useAuth() {
  const [loggedIn, setLoggedIn] = useState(isLoggedIn);

  useEffect(() => {
    let active = true;
    void finishLoginFromCallback()
      .then(() => {
        if (active) setLoggedIn(isLoggedIn());
      })
      .catch((error: unknown) => console.warn("Cognito 로그인 완료 처리에 실패했습니다.", error));
    return () => {
      active = false;
    };
  }, []);

  const handleAuth = useCallback(async () => {
    if (isLoggedIn()) {
      logout();
      return;
    }
    if (!await beginLogin()) {
      window.alert("로컬 시연에서는 게스트 모드로 이용합니다. 배포 후 Cognito 로그인이 활성화됩니다.");
    }
  }, []);

  return { loggedIn, handleAuth };
}
