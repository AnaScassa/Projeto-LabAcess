import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export async function registrarLogSistema(acao: string, pagina: string): Promise<void> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/registrar-log-sistema/`, {
    method: "POST",
    body: JSON.stringify({ acao, pagina }),
  });

  if (!response.ok) {
    throw new Error(`Erro ao registrar log do sistema: HTTP ${response.status}`);
  }
}

export async function registrarAcaoSistema(acao: string): Promise<void> {
  try {
    await registrarLogSistema(acao, window.location.pathname);
  } catch (error) {
    console.error(`Erro ao registrar a ação "${acao}":`, error);
  }
}
