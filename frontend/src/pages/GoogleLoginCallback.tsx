import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { APP_BASE_PATH, USERS_API_BASE } from "../utils/static";
import { getTokenUserData, storeUserPermissions } from "../services/auth";
import { registrarEmail } from "../services/email";
import { registrarAcaoSistema } from "../services/logSistema";

type GoogleLoginResponse = {
  access: string;
  refresh: string;
  id: string | number;
  email: string;
  username: string;
  is_staff: boolean;
  is_superuser: boolean;
};

export default function GoogleLoginCallback() {
  const hasStarted = useRef(false);
  const [mensagem, setMensagem] = useState("Finalizando login com Google...");

  useEffect(() => {
    if (hasStarted.current) return;
    hasStarted.current = true;
    let active = true;

    const finalizarLogin = async () => {
      try {
        const response = await fetch(`${USERS_API_BASE}/api/oauth/google/token/`, {
          credentials: "include",
        });

        if (!response.ok) {
          if (response.status === 401 || response.status === 403) {
            window.location.replace(
              `${APP_BASE_PATH}/login?google_error=invalid_credentials`,
            );
            return;
          }

          const error = await response.json().catch(() => ({}));
          throw new Error(
            error.detail || "Não foi possível concluir o login com Google.",
          );
        }

        const data: GoogleLoginResponse = await response.json();
        localStorage.setItem("access", data.access);
        localStorage.setItem("refresh", data.refresh);
        const userId = data.id ? String(data.id) : getTokenUserData(data.access).id;
        if (userId) {
          localStorage.setItem("id", userId);
        }
        localStorage.setItem("username", data.username);
        localStorage.setItem("email", data.email);
        storeUserPermissions(data, data.access);

        await registrarAcaoSistema("Login");

        try {
          const emailResponse = await registrarEmail();
          if (!emailResponse.ok) {
            console.error("Erro ao registrar email:", await emailResponse.text());
          }
        } catch (error) {
          console.error("Erro ao registrar email:", error);
        }

        window.location.replace(`${APP_BASE_PATH}/`);
      } catch (error) {
        console.error(error);
        if (active) {
          setMensagem(
            error instanceof Error ? error.message : "Erro ao conectar com o servidor.",
          );
        }
      }
    };

    void finalizarLogin();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="login-page" style={{ minHeight: "100vh" }}>
      <div className="login-box">
        <div className="card card-outline card-primary">
          <div className="card-body text-center">
            <p className="login-box-msg">{mensagem}</p>
            {mensagem !== "Finalizando login com Google..." && (
              <Link className="btn btn-primary btn-block" to="/login">
                Voltar ao login
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
