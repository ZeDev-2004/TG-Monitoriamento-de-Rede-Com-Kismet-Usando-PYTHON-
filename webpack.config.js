const path    = require('path');
const MiniCssExtractPlugin = require('mini-css-extract-plugin');
const CssMinimizerPlugin   = require('css-minimizer-webpack-plugin');
const TerserPlugin         = require('terser-webpack-plugin');
const CopyPlugin           = require('copy-webpack-plugin');

const isDev = process.env.NODE_ENV !== 'production';

module.exports = {
  // ── Modo ─────────────────────────────────────
  mode: isDev ? 'development' : 'production',

  // ── Entrada ──────────────────────────────────
  entry: './web/public/asset/js/bundle.js',

  // ── Saída ────────────────────────────────────
  output: {
    path    : path.resolve(__dirname, 'web/public/dist'),
    filename: isDev ? 'bundle.js' : 'bundle.[contenthash].js',
    clean   : true, // limpa a pasta dist a cada build
  },

  // ── Source Maps (só dev) ─────────────────────
  devtool: isDev ? 'source-map' : false,

  // ── Módulos / Loaders ─────────────────────────
  module: {
    rules: [

      // ── JavaScript ──
      {
        test   : /\.js$/,
        exclude: /node_modules/,
        use    : {
          loader : 'babel-loader',
          options: {
            presets: ['@babel/preset-env'],
          },
        },
      },

      // ── CSS ──
      {
        test: /\.css$/i,
        use : [
          isDev ? 'style-loader' : MiniCssExtractPlugin.loader,
          'css-loader',
        ],
      },

      // ── Imagens ──
      {
        test: /\.(png|jpe?g|gif|svg|webp|ico)$/i,
        type: 'asset/resource',
        generator: {
          filename: 'images/[name].[hash][ext]',
        },
      },

      // ── Fontes ──
      {
        test: /\.(woff2?|eot|ttf|otf)$/i,
        type: 'asset/resource',
        generator: {
          filename: 'fonts/[name].[hash][ext]',
        },
      },

    ],
  },

  // ── Plugins ───────────────────────────────────
  plugins: [

    // Extrai CSS em arquivo separado (só prod)
    ...(isDev ? [] : [
      new MiniCssExtractPlugin({
        filename: 'styles.[contenthash].css',
      }),
    ]),

    // Copia arquivos estáticos (imagens, etc.)
    new CopyPlugin({
      patterns: [
        {
          from   : 'web/public/asset/images',
          to     : 'images',
          noErrorOnMissing: true,
        },
      ],
    }),

  ],

  // ── Otimização (prod) ─────────────────────────
  optimization: {
    minimize : !isDev,
    minimizer: [
      new TerserPlugin({
        terserOptions: { compress: { drop_console: true } },
      }),
      new CssMinimizerPlugin(),
    ],
    // Separa dependências externas em chunk separado
    splitChunks: {
      chunks: 'all',
    },
  },

  // ── Resolve ───────────────────────────────────
  resolve: {
    extensions: ['.js', '.json'],
  },

  // ── Stats ─────────────────────────────────────
  stats: isDev ? 'minimal' : 'normal',
};
