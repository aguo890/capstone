# Base image
FROM node:20-alpine

# Copy dependencies
COPY app /

# Set working directory
WORKDIR /app

# Install dependencies
RUN npm install

# Copy app files
COPY . .

# Expose port for React dev server
EXPOSE 3000

# Default command
CMD ["npm", "start"]
