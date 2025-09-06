FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy source code
COPY . .

# Create a simple build output for now
RUN mkdir -p dist && echo '<!DOCTYPE html><html><head><title>IntelliQueue</title></head><body><h1>IntelliQueue - Building...</h1><p>Frontend is being built. Please use the backend API at port 8000.</p></body></html>' > dist/index.html

# Use nginx to serve the built app
FROM nginx:alpine
COPY --from=0 /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
