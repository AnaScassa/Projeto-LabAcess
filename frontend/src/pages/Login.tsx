import { fazerLogin } from "../services/login";
import { registrarEmail } from "../services/email";
import { registrarAcaoSistema } from "../services/logSistema";
import { getTokenUserData, storeUserPermissions } from "../services/auth";
import { APP_BASE_PATH, USERS_API_BASE } from "../utils/static";
import { useEffect, useState } from "react";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [mensagem, setMensagem] = useState("");
  const [isEntrando, setIsEntrando] = useState(false);

  useEffect(() => {
    const googleError = new URLSearchParams(window.location.search).get("google_error");
    if (googleError === "invalid_credentials") {
      setMensagem("Usuário ou senha inválidos");
    }
  }, []);

  const handleLogin = async () => {
    try {
      const response = await fazerLogin(username, password);

      if (response.status === 503) {
        setMensagem("Não foi possível sincronizar as permissões. Tente novamente.");
        return false;
      }

      if (!response.ok) {
        setMensagem("Usuário ou senha inválidos");
        return false;
      }

      const data = await response.json();

      if (data.is_staff !== true && data.is_superuser !== true) {
        setMensagem("Apenas usuários staff ou superusuários podem acessar o sistema");
        return false;
      }

      localStorage.setItem("access", data.access);
      localStorage.setItem("refresh", data.refresh);
      const tokenUserData = getTokenUserData(data.access);
      const userId = data.id ? String(data.id) : tokenUserData.id;
      if (userId) {
        localStorage.setItem("id", userId);
      }
      localStorage.setItem("username", username);
      storeUserPermissions(data, data.access);

      if (data.email) {
        localStorage.setItem("email", data.email);
      }

      return true;

    } catch (error) {
      console.error(error);
      setMensagem("Erro ao conectar com o servidor");
      return false;
    }
  };

  const handleEmail = async () => {
    try {
      const response = await registrarEmail();

      if (!response.ok) {
        const erro = await response.text();
        console.error("Erro ao registrar email:", erro);
        return false;
      }

      return true;

    } catch (error) {
      console.error("Erro ao registrar email:", error);
      return false;
    }
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isEntrando) return;

    setIsEntrando(true);
    setMensagem("");

    try {
      const loginSucesso = await handleLogin();

      if (!loginSucesso) {
        return;
      }

      await registrarAcaoSistema("Login");
      await handleEmail();
      window.location.replace(`${APP_BASE_PATH}/`);
    } finally {
      setIsEntrando(false);
    }
  };

  const handleGoogleLogin = () => {
    const callbackUrl = `${window.location.origin}${APP_BASE_PATH}/login/google/callback`;
    const googleLoginUrl = new URL(`${USERS_API_BASE}/accounts/google/login/`);
    googleLoginUrl.searchParams.set("process", "login");
    googleLoginUrl.searchParams.set("next", callbackUrl);
    window.location.assign(googleLoginUrl.toString());
  };

  return (
    <div className="login-page" style={{ minHeight: "100vh" }}>
      <div className="login-box">

        <div className="card card-outline card-primary">
          <div className="card-header text-center">
            <h3>
              <b>Controle</b>Lab
            </h3>
          </div>

          <div className="card-body">
            <p className="login-box-msg">Faça login para continuar</p>

            <form onSubmit={handleSubmit}>

              <div className="input-group mb-3">
                <input type="text" className="form-control" placeholder="Usuário" value={username} onChange={(e) => setUsername(e.target.value)}/>
                <div className="input-group-append">
                  <div className="input-group-text">
                    <span className="fas fa-user"></span>
                  </div>
                </div>
              </div>

              <div className="input-group mb-3">
                <input type="password" className="form-control" placeholder="Senha" value={password} onChange={(e) => setPassword(e.target.value)}/>
                <div className="input-group-append">
                  <div className="input-group-text">
                    <span className="fas fa-lock"></span>
                  </div>
                </div>
              </div>

              {mensagem && (
                <div className="alert alert-danger text-center p-2">
                  {mensagem}
                </div>
              )}

              <div className="row">
                <div className="col-12">
                  <button type="submit" className="btn btn-primary btn-block" disabled={isEntrando}>
                    {isEntrando ? "Entrando..." : "Entrar"}
                  </button>
                </div>
              </div>

            </form>

            <div className="text-center my-3">ou</div>
            <button type="button" className="btn btn-outline-secondary btn-block" onClick={handleGoogleLogin}>
              <i className="fab fa-google mr-2" aria-hidden="true"></i>
              Entrar com Google
            </button>
          </div>
        </div>

      </div>
    </div>
  );
}
