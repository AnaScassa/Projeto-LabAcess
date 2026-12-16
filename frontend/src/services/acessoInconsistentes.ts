import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export interface AcessoIndevido {
    id: number;
    usuario_id: string;
    usuario?: string;
    usuario__nome_usuario?: string;
    data_acesso: string;
    desc_evento: string;
    desc_area?: string;
    porta?: string;
    ent_sai: string;
}

export const buscarAcessosInconsistentes = async (): Promise<AcessoIndevido[]> => {
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/acessos-inconsistentes/`, {
        method: "GET",
    });

    if (!response.ok) {
        throw new Error(`Erro: ${response.status}`);
    }

    return response.json() as Promise<AcessoIndevido[]>;
};
