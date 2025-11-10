// Basic configuration
module.exports = {
  port: process.env.PORT || 3001,
  mongoUri: process.env.MONGODB_URI || 'mongodb://localhost:27017/prediction_market',
  nodeEnv: process.env.NODE_ENV || 'development',
};