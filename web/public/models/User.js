const mongoose = require('mongoose');
const bcrypt   = require('bcryptjs');

const UserSchema = new mongoose.Schema({
  username: {
    type     : String,
    required : true,
    unique   : true,
    trim     : true,
    minlength: 3,
    maxlength: 30,
  },
  email: {
    type     : String,
    required : true,
    unique   : true,
    trim     : true,
    lowercase: true,
  },
  password: {
    type     : String,
    required : true,
    minlength: 6,
  },
  createdAt: {
    type   : Date,
    default: Date.now,
  },
});

// Hash da senha antes de salvar
UserSchema.pre('save', async function () {
  if (!this.isModified('password')) return;
  this.password = await bcrypt.hash(this.password, 10);
});

// Método para comparar senha no login
UserSchema.methods.comparePassword = async function (senha) {
  return bcrypt.compare(senha, this.password);
};

module.exports = mongoose.model('User', UserSchema);