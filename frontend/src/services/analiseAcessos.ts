import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type MatrizMinutos = number[][];

export type CategoriaAnaliseAcessos = {
    categoria: string;
    minutos_por_dia_semana: MatrizMinutos;
    total_minutos: number;
};

export type PortaAnaliseAcessos = {
    porta: string;
    categorias: CategoriaAnaliseAcessos[];
    minutos_por_dia_semana: MatrizMinutos;
    total_minutos: number;
};

export type AnaliseAcessos = {
    dias_semana: string[];
    horas: number[];
    portas: PortaAnaliseAcessos[];
};

export const buscarAnaliseAcessos = async (
    dataInicio: string,
    dataFim: string,
): Promise<AnaliseAcessos> => {
    const parametros = new URLSearchParams({
        data_inicio: dataInicio,
        data_fim: dataFim,
    });
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/analise-acessos/?${parametros}`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
        }
    });

    if (!response.ok) {
        throw new Error(`Erro: ${response.status}`);
    }

    return response.json() as Promise<AnaliseAcessos>;
};