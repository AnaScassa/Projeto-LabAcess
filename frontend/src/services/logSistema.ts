import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type LogSistema = {
  id: number;
  id_usuario: string;
  acao: string;
  pagina: string;
  data_hora: string;
};

export async function registrarLogSistema(acao: string, pagina: string): Promise<void> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/registrar-log-sistema/`, {
    method: "POST",
    body: JSON.stringify({ acao, pagina }),
  });

  if (!response.ok) {
    throw new Error(`Erro ao registrar log do sistema: HTTP ${response.status}`);
  }
}

export async function listarLogsSistema(): Promise<LogSistema[]> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/listar-logs-sistema/`);

  if (!response.ok) {
    throw new Error(`Erro ao carregar logs do sistema: HTTP ${response.status}`);
  }

  return response.json() as Promise<LogSistema[]>;
}

export async function registrarAcaoSistema(acao: string): Promise<void> {
  try {
    await registrarLogSistema(acao, window.location.pathname);
  } catch (error) {
    console.error(`Erro ao registrar a ação "${acao}":`, error);
  }
}
