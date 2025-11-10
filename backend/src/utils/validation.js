/**
 * Validation Utilities
 * Common validation and sanitization functions
 */

/**
 * Common validation utilities
 */
const ValidationUtils = {
  // Validate Ethereum address
  isValidEthereumAddress(address) {
    return /^0x[a-fA-F0-9]{40}$/.test(address);
  },

  // Validate email format
  isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  },

  // Validate date
  isValidDate(date) {
    return date instanceof Date && !isNaN(date);
  },

  // Validate positive number
  isPositiveNumber(value) {
    return typeof value === 'number' && value > 0;
  },

  // Validate string length
  isValidStringLength(str, minLength = 1, maxLength = 1000) {
    return typeof str === 'string' && 
           str.trim().length >= minLength && 
           str.trim().length <= maxLength;
  },

  // Sanitize string input
  sanitizeString(str) {
    if (typeof str !== 'string') return '';
    return str.trim().replace(/[<>]/g, '');
  },

  // Validate and sanitize number
  sanitizeNumber(value, defaultValue = 0) {
    const num = parseFloat(value);
    return isNaN(num) ? defaultValue : num;
  },

  // Validate string with specific requirements
  isValidString(str, minLength = 1, maxLength = 1000) {
    return this.isValidStringLength(str, minLength, maxLength);
  },

  // Validate category
  isValidMarketCategory(category) {
    const validCategories = [
      'weather',
    'sports',
    'politics',
    'entertainment',
    'technology',
    'finance',
    'crypto',
    'stock',
    'general'
    ];
    return validCategories.includes(category);
  },

  // Validate future date
  isValidFutureDate(date) {
    const inputDate = new Date(date);
    return this.isValidDate(inputDate) && inputDate > new Date();
  },

  // Validate prediction event title
  isValidEventTitle(title) {
    if (!this.isValidString(title, 5, 200)) {
      return false;
    }
    // Check for sensitive words
    const sensitiveWords = ['hack', 'attack', 'scam', 'fraud', 'illegal'];
    const lowerTitle = title.toLowerCase();
    return !sensitiveWords.some(word => lowerTitle.includes(word));
  },

  // Validate prediction event description
  isValidEventDescription(description) {
    return this.isValidString(description, 10, 1000);
  },

  // Validate bet amount
  isValidBetAmount(amount) {
    const num = parseFloat(amount);
    return !isNaN(num) && num > 0 && num <= 1000000; // Maximum 1 million
  },

  // Validate template ID
  isValidTemplateId(templateId) {
    return typeof templateId === 'string' && templateId.length > 0;
  },

  // Validate API parameters
  isValidApiParams(params) {
    if (!params || typeof params !== 'object') {
      return false;
    }
    
    // Check required parameters
    const requiredParams = ['city', 'date'];
    return requiredParams.every(param => params.hasOwnProperty(param));
  },

  // Validate market status
  isValidMarketStatus(status) {
    const validStatuses = ['active', 'expired', 'resolved', 'cancelled'];
    return validStatuses.includes(status);
  },

  // Validate result value (0 or 1)
  isValidResult(result) {
    return result === 0 || result === 1;
  },

  // Validate user ID
  isValidUserId(userId) {
    return typeof userId === 'string' && userId.length > 0;
  },

  // Validate market ID
  isValidMarketId(marketId) {
    return this.isValidEthereumAddress(marketId);
  },

  // Validate timestamp
  isValidTimestamp(timestamp) {
    const num = parseInt(timestamp);
    return !isNaN(num) && num > 0 && num <= Date.now() + 365 * 24 * 60 * 60 * 1000; // Not more than one year later
  },

  // Validate price (between 0-1)
  isValidPrice(price) {
    const num = parseFloat(price);
    return !isNaN(num) && num >= 0 && num <= 1;
  },

  // Validate token amount
  isValidTokenAmount(amount) {
    const num = parseFloat(amount);
    return !isNaN(num) && num >= 0;
  },

  // Validate complete prediction event data
  validatePredictionEvent(eventData) {
    const errors = [];

    if (!this.isValidEventTitle(eventData.title)) {
      errors.push('Invalid event title');
    }

    if (!this.isValidEventDescription(eventData.description)) {
      errors.push('Invalid event description');
    }

    if (!this.isValidMarketCategory(eventData.category)) {
      errors.push('Invalid event category');
    }

    if (!this.isValidFutureDate(eventData.endTime)) {
      errors.push('End time must be in the future');
    }

    if (!this.isValidTemplateId(eventData.templateId)) {
      errors.push('Invalid template ID');
    }

    if (!this.isValidApiParams(eventData.inputParams)) {
      errors.push('Invalid API parameters');
    }

    return {
      isValid: errors.length === 0,
      errors: errors
    };
  },

  // Validate market creation data
  validateMarketCreation(marketData) {
    const errors = [];

    if (!this.isValidEthereumAddress(marketData.creator)) {
      errors.push('Invalid creator address');
    }

    if (!this.isValidBetAmount(marketData.initialAmount)) {
      errors.push('Invalid initial bet amount');
    }

    if (!this.isValidPrice(marketData.initialPrice)) {
      errors.push('Invalid initial price');
    }

    return {
      isValid: errors.length === 0,
      errors: errors
    };
  },

  // Validate bet data
  validateBet(betData) {
    const errors = [];

    if (!this.isValidEthereumAddress(betData.user)) {
      errors.push('Invalid user address');
    }

    if (!this.isValidMarketId(betData.marketId)) {
      errors.push('Invalid market ID');
    }

    if (!this.isValidBetAmount(betData.amount)) {
      errors.push('Invalid bet amount');
    }

    if (!this.isValidPrice(betData.price)) {
      errors.push('Invalid bet price');
    }

    return {
      isValid: errors.length === 0,
      errors: errors
    };
  }
};

module.exports = ValidationUtils;