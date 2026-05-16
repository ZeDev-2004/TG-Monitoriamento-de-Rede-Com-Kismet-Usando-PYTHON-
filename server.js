require('dotenv').config();
require('dns').setServers(['8.8.8.8', '1.1.1.1']);

const express           = require('express');
const path              = require('path');
const kismetRoutes      = require('./routes/routes');
const sessionMiddleware = require('./web/public/asset/middleware/session');
const { isAuthenticated, isGuest }        = require('./web/public/asset/middleware/auth');
const { validateLogin, validateRegistro } = require('./web/public/asset/middleware/validate');
const connectDB  = require('./web/db/connect');
const authCtrl   = require('./web/public/asset/controllers/authController');
const dashCtrl   = require('./web/public/asset/controllers/dashboardController');

const app  = express();
const PORT = process.env.PORT || 3000;

// ── MongoDB ──────────────────────────────────
connectDB();

// ── View engine ──────────────────────────────
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'web/public/views'));

// ── Static files ─────────────────────────────
app.use(express.static(path.join(__dirname, 'web/public')));

// ── Body parsers ─────────────────────────────
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// ── Session ───────────────────────────────────
app.use(sessionMiddleware);

// ── Rotas públicas ────────────────────────────
app.get('/',         isGuest, authCtrl.getLogin);
app.get('/registro', isGuest, authCtrl.getRegistro);

app.post('/login', validateLogin, authCtrl.postLogin);

app.post('/registro', (req, res, next) => {
  console.log('body:', req.body);
  next();
}, validateRegistro, authCtrl.postRegistro);

app.post('/logout', authCtrl.postLogout);
app.post('/api/usuarios', authCtrl.postCriarUsuario);

// ── Rotas protegidas ──────────────────────────
app.use('/kismet', isAuthenticated, kismetRoutes);
app.get('/painel', isAuthenticated, dashCtrl.getDashboard);



// ── 404 ───────────────────────────────────────
app.use((req, res) => {
  res.status(404).render('includes/404', { path: req.path });
});

// ── Start ─────────────────────────────────────
app.listen(PORT, () => {
  console.log(`\n  ✅  Servidor rodando em http://localhost:${PORT}`);
  console.log(`  📡  Suporte Kismet: http://localhost:${PORT}/kismet/suporte\n`);
});