import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type ConfiguracaoPorta = {
  porta: string;
  apontamento: string;
};

export async function listarConfiguracaoPortas(): Promise<ConfiguracaoPorta[]> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/portas/`);

  if (!response.ok) {
    throw new Error(`Erro ao buscar as portas: HTTP ${response.status}`);
  }

  return response.json() as Promise<ConfiguracaoPorta[]>;
}

export async function alterarApontamentoPorta(
  porta: string,
  apontamento: string,
): Promise<ConfiguracaoPorta & { message: string }> {
  const response = await authFetch(
    `${SMARTCARD_API_BASE}/api/portas/${encodeURIComponent(porta)}/apontamento/`,
    {
      method: "POST",
      body: JSON.stringify({ apontamento }),
    },
  );

  const body = await response.json().catch(() => null) as
    | (ConfiguracaoPorta & { message?: string; detail?: string })
    | null;

  if (!response.ok) {
    throw new Error(body?.detail ?? `Erro ao alterar o apontamento: HTTP ${response.status}`);
  }

  return body as ConfiguracaoPorta & { message: string };
}
