import type { Usuario } from "../types/Usuario";

type AcessoAtivo = {
  usuario_id: string;
  desc_area: string;
  ent_sai: string;
  data_acesso: string;
};

async function buscarComCertificado<T>(recurso: string): Promise<T> {
  const response = await fetch(
    `${window.location.origin}/smartcard/api/${recurso}`,
    {
      headers: { Accept: "application/json" },
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(`Falha ao carregar os dados (HTTP ${response.status}).`);
  }

  return response.json() as Promise<T>;
}

export function carregarUsuariosComCertificado(): Promise<Usuario[]> {
  return buscarComCertificado<Usuario[]>("usuarios/");
}

export function carregarAcessosAtivosComCertificado(): Promise<AcessoAtivo[]> {
  return buscarComCertificado<AcessoAtivo[]>("usuarios-ativos/");
}
