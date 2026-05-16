// ── Auth Middleware ──────────────────────────
// Protege rotas: só usuários logados passam.
// Se não estiver logado, redireciona para o login.

function isAuthenticated(req, res, next) {
  if (req.session && req.session.userId) {
    return next();
  }
  return res.redirect('/');
}

// Impede usuário já logado de acessar login/registro
function isGuest(req, res, next) {
  if (req.session && req.session.userId) {
    return res.redirect('/painel');
  }
  return next();
}

module.exports = { isAuthenticated, isGuest };
