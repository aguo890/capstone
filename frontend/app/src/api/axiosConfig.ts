import axios from 'axios';

// Create a new instance of axios
const api = axios.create({
    baseURL: 'http://localhost:8000', // Your API base URL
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