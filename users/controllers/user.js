const bcrypt = require("bcrypt");
const User = require("../models/user");
const { hashEmail } = require("../utils/fieldCrypto");

async function encrypt_password(user) {
  const salt = await bcrypt.genSalt();
  user.password_hash = await bcrypt.hash(user.password, salt);

  delete user.password;

  return user;
}

module.exports.getAll = async () => {
  const users = await User.find().sort({ _id: 1 }).exec();

  return users.map((u) => u.toJSON());
};


module.exports.getOne = async (user_id) => {
  const user = await User.findOne({ _id: user_id }).exec();
  return user ? user.toJSON() : null;
};

module.exports.getOneEmail = async (email) => {
  const emailHash = hashEmail(email);
  const user = await User.findOne({ email_hash: emailHash }).exec();
  return user ? user.toJSON() : null;
};

// Like getOneEmail, but keeps password_hash (which toJSON strips) so the
// password can be checked on login. Never send the result to a client as is.
module.exports.getOneEmailWithPassword = async (email) => {
  const emailHash = hashEmail(email);
  const user = await User.findOne({ email_hash: emailHash }).exec();
  return user ? { ...user.toJSON(), password_hash: user.password_hash } : null;
};


module.exports.create = async (user) => {
  try {
    const encrypt_user = await encrypt_password(user);
    const created = await User.create(encrypt_user);
    // devolve já o objeto JSON com email desencriptado e campos sensíveis removidos
    return created.toJSON();
  } catch (error) {
    if (error.code === 11000 && error.keyPattern && error.keyPattern.email_hash) {
      throw Error("The given email is already in use.");
    }
    throw error;
  }
};

module.exports.updatePassword = async (user_id, user) => {
  const encrypt_user = await encrypt_password(user);

  return User.updateOne({ _id: user_id }, encrypt_user);
};

module.exports.update = async (user_id, user) => {
  return User.updateOne({ _id: user_id }, user);
};

module.exports.delete = (user_id) => {
  return User.deleteOne({ _id: user_id });
};

// Atomic: several refunds may arrive at the same time
module.exports.refundOperations = async (user_id, day, ops) => {
  const refunded = await User.updateOne(
    { _id: user_id, operations: { $elemMatch: { day, processed: { $gte: ops } } } },
    { $inc: { "operations.$.processed": -ops } },
  );
  if (refunded.matchedCount === 0) {
    await User.updateOne(
      { _id: user_id, operations: { $elemMatch: { day } } },
      { $set: { "operations.$.processed": 0 } },
    );
  }
};
