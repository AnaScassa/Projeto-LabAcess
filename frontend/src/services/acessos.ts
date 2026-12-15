import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export interface Acesso {
  id: number;
  usuario: string;
  data_acesso: string | null;
  desc_evento: string;
  desc_area: string;
  desc_leitor: string;
  ent_sai: string;
  eh_agendado: boolean;
  categoriaUsuario: string | null;
}

export interface ResumoHorasAcessos {
  anos_disponiveis: number[];
  ano_inicial: number | null;
  minutos_por_mes: Record<string, number>;
}

export interface UsuarioAtivoRanking {
  usuario: string;
  minutos: number;
}

export async function carregarAcessos(): Promise<Acesso[]> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/acessos/`);

  if (!response.ok) {
    throw new Error(`Erro ao carregar acessos: HTTP ${response.status}`);
  }

  return response.json() as Promise<Acesso[]>;
}

export async function carregarResumoHorasAcessos(): Promise<ResumoHorasAcessos> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/acessos-por-ano-mes/`);

  if (!response.ok) {
    throw new Error(`Erro ao carregar resumo de horas de acesso: HTTP ${response.status}`);
  }

  return response.json() as Promise<ResumoHorasAcessos>;
}

export async function carregarRankingUsuariosAtivos(): Promise<UsuarioAtivoRanking[]> {
  const response = await authFetch(`${SMARTCARD_API_BASE}/api/ranking-usuarios-ativos/`);

  if (!response.ok) {
    throw new Error(`Erro ao carregar ranking de usuários ativos: HTTP ${response.status}`);
  }

  return response.json() as Promise<UsuarioAtivoRanking[]>;
}
