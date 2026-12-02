import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type PermissoesUsuario = {
  is_staff: boolean;
  is_superuser: boolean;
};

export async function verificarPermissoes(): Promise<PermissoesUsuario> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/acesso/verificar-permissoes/`);

  if (!response.ok) {
    throw new Error(`Erro ao verificar permissões: HTTP ${response.status}`);
  }

  return (await response.json()) as PermissoesUsuario;
}