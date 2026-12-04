import { APP_BASE_PATH, SMARTCARD_API_BASE } from "../utils/static";

export async function fazerLogout() {
  const accessToken = localStorage.getItem("access");

  try {
    if (accessToken) {
      const response = await fetch(`${SMARTCARD_API_BASE}/api/acesso/logoff/`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
        credentials: "include",
      });

      if (!response.ok) {
        console.error("Não foi possível encerrar a sessão no servidor:", response.status);
      }
    }
  } catch (error) {
    console.error("Erro ao encerrar a sessão no servidor:", error);
  } finally {
    localStorage.clear();
    window.location.replace(`${APP_BASE_PATH}/login`);
  }
}
