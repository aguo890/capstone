import axios from 'axios';

// Create a new instance of axios
// Uses VITE_API_URL if set (Production), falls back to localhost (Dev)
const api = axios.create({
    // Webpack/Create-React-App uses process.env and requires REACT_APP_ prefix
    baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
});

// Use an interceptor to add the auth token to every request
api.interceptors.request.use(
    (config) => {
        // Retrieve the token from localStorage (or wherever you store it)
        const token = localStorage.getItem('token');

        if (token) {
            // If the token exists, add it to the Authorization header
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    },
    (error) => {
        // Handle request errors here
        return Promise.reject(error);
    }
);

export default api;