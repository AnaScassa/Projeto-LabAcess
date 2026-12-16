import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type UsuarioAtivoPorPorta = {
  usuario_id: string;
  nome_usuario: string;
  data_acesso: string;
};

export type PortaComUsuariosAtivos = {
  porta: string;
  apontamento: string;
  usuarios: UsuarioAtivoPorPorta[];
  filhos: PortaComUsuariosAtivos[];
};

export async function getUsuariosAtivos() {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/usuarios-ativos/`, {
    method: "GET",
  });
              
  if (!response.ok) {
    throw new Error("Erro ao buscar usuários ativos");
  }

  return response.json();
}

export async function getUsuariosAtivosPorPorta(): Promise<PortaComUsuariosAtivos[]> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/usuarios-ativos-por-porta/`);

  if (!response.ok) {
    throw new Error(`Erro ao buscar usuários ativos por porta: HTTP ${response.status}`);
  }

  return response.json() as Promise<PortaComUsuariosAtivos[]>;
}