const User = require('../../models/User');

// GET /
exports.getLogin = (req, res) => {
  res.render('includes/login', { msg: null });
};

// GET /registro
exports.getRegistro = (req, res) => {
  res.render('includes/registro', { msg: null });
};

// POST /login
exports.postLogin = async (req, res) => {
  const { username, password } = req.body;
  try {
    const user = await User.findOne({ username });
    if (!user) {
      return res.render('includes/login', {
        msg: { type: 'error', text: 'Usuário não encontrado.' }
      });
    }
    const match = await user.comparePassword(password);
    if (!match) {
      return res.render('includes/login', {
        msg: { type: 'error', text: 'Senha incorreta.' }
      });
    }
    req.session.userId   = user._id;
    req.session.username = user.username;
    res.redirect('/painel');
  } catch (err) {
    console.error('[postLogin]', err.message);
    res.render('includes/login', {
      msg: { type: 'error', text: 'Erro interno. Tente novamente.' }
    });
  }
};

// POST /registro
exports.postRegistro = async (req, res) => {
  const { username, email, password } = req.body;
  try {
    const existeUsername = await User.findOne({ username });
    if (existeUsername) {
      return res.render('includes/registro', {
        msg: { type: 'warning', text: 'Este nome de usuário já está em uso.' }
      });
    }
    const existeEmail = await User.findOne({ email });
    if (existeEmail) {
      return res.render('includes/registro', {
        msg: { type: 'warning', text: 'Este e-mail já está cadastrado.' }
      });
    }
    await new User({ username, email, password }).save();
    res.render('includes/login', {
      msg: { type: 'success', text: 'Conta criada com sucesso! Faça login.' }
    });
  } catch (err) {
    console.error('[postRegistro]', err.message);
    res.render('includes/registro', {
      msg: { type: 'error', text: 'Erro interno. Tente novamente.' }
    });
  }
};

// POST /logout
exports.postLogout = (req, res) => {
  req.session.destroy(() => res.redirect('/'));
};

// POST /api/usuarios  — cria usuário via API (retorna JSON)
exports.postCriarUsuario = async (req, res) => {
  const { username, email, password } = req.body;
  try {
    const existeUsername = await User.findOne({ username });
    if (existeUsername) {
      return res.status(409).json({ error: 'Nome de usuário já em uso.' });
    }
    const existeEmail = await User.findOne({ email });
    if (existeEmail) {
      return res.status(409).json({ error: 'E-mail já cadastrado.' });
    }
    const novoUser = await new User({ username, email, password }).save();
    res.status(201).json({
      message : 'Usuário criado com sucesso.',
      usuario : { id: novoUser._id, username: novoUser.username, email: novoUser.email }
    });
  } catch (err) {
    console.error('[postCriarUsuario]', err.message);
    res.status(500).json({ error: 'Erro interno.' });
  }
};