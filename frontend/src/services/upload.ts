import { SMARTCARD_API_BASE } from "../utils/static";
import { registrarAcaoSistema } from "./logSistema";

export const fazerUpload = async (file: File) => {
  try {
    const formData = new FormData();
    formData.append("file", file);

    const token = localStorage.getItem("access");

    const res = await fetch(`${SMARTCARD_API_BASE}/api/upload-xls/`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    });

    if (!res || !res.ok) {
      return null;
    }

    const resultado = await res.json();
    await registrarAcaoSistema("Upload");
    return resultado;
  } catch (error) {
    console.error(error);
    return null;
  }
};