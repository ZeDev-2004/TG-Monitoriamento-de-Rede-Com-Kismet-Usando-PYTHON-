// GET /painel
exports.getDashboard = (req, res) => {
  res.render('includes/dashboard_publico', { msg: null });
};
