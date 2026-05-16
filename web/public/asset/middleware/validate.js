// ── Validate Middleware ──────────────────────
// Valida os campos de login e registro antes
// de chegar no controller/rota.

function validateLogin(req, res, next) {
  const { username, password } = req.body;

  if (!username || username.trim() === '') {
    return res.render('includes/login', {
      msg: { type: 'error', text: 'O campo usuário é obrigatório.' }
    });
  }

  if (!password || password.trim() === '') {
    return res.render('includes/login', {
      msg: { type: 'error', text: 'O campo senha é obrigatório.' }
    });
  }

  next();
}

function validateRegistro(req, res, next) {
  const { username, email, password, confirm } = req.body;

  if (!username || username.trim().length < 3) {
    return res.render('includes/registro', {
      msg: { type: 'error', text: 'O usuário deve ter pelo menos 3 caracteres.' }
    });
  }

  if (!email || !email.includes('@')) {
    return res.render('includes/registro', {
      msg: { type: 'error', text: 'Informe um e-mail válido.' }
    });
  }

  if (!password || password.length < 6) {
    return res.render('includes/registro', {
      msg: { type: 'error', text: 'A senha deve ter pelo menos 6 caracteres.' }
    });
  }

  if (password !== confirm) {
    return res.render('includes/registro', {
      msg: { type: 'error', text: 'As senhas não coincidem.' }
    });
  }

  next();
}

module.exports = { validateLogin, validateRegistro };
