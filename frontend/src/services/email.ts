import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";
import { registrarAcaoSistema } from "./logSistema";

export const listaEmails = async () => {
    return await authFetch(`${SMARTCARD_API_BASE}/api/lista-emails/`);
};

export const registroEmails = async () => {
    return await authFetch(`${SMARTCARD_API_BASE}/api/registro-emails/`);
};

export const cadastrarEmail = async (email: string) => {
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/cadastrar-email/`, {
      method: "POST",
      headers: {
          "Content-Type": "application/json",
      },
      body: JSON.stringify({ email }),
    });
    if (response.ok) {
        await registrarAcaoSistema("Cadastrou email");
    }
    return response;
};

export const desativarEmail = async (id: number) => {
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/desativar-emails/${id}/`, {
      method: "PATCH",
    });
    if (response.ok) {
        await registrarAcaoSistema("Excluiu email");
    }
    return response;
};

export async function registrarEmail() {
  const token = localStorage.getItem("access");

  if (!token) {
    throw new Error("Token não encontrado");
  }

  return fetch(`${SMARTCARD_API_BASE}/api/registrar-email/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${token}`,
    },
  });
}
