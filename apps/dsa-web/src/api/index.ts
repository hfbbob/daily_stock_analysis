import axios from 'axios';
import { API_BASE_URL } from '../utils/constants';
import { attachParsedApiError, isLocalConnectionFailure } from './error';

const MAX_RETRIES = 2;
const RETRYABLE_STATUS_CODES = [502, 503, 504];
const RETRY_DELAY_MS = 1000;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error.config;

    if (error.response?.status === 401) {
      const path = window.location.pathname + window.location.search;
      if (!path.startsWith('/login')) {
        const redirect = encodeURIComponent(path);
        window.location.assign(`/login?redirect=${redirect}`);
      }
      attachParsedApiError(error);
      return Promise.reject(error);
    }

    if (
      config
      && !config.__isRetry
      && (RETRYABLE_STATUS_CODES.includes(error.response?.status) || isLocalConnectionFailure(error))
    ) {
      config.__isRetry = true;
      config.__retryCount = (config.__retryCount || 0) + 1;

      if (config.__retryCount <= MAX_RETRIES) {
        await new Promise((resolve) => setTimeout(resolve, RETRY_DELAY_MS * config.__retryCount));
        return apiClient(config);
      }
    }

    attachParsedApiError(error);
    return Promise.reject(error);
  }
);

declare module 'axios' {
  interface InternalAxiosRequestConfig {
    __isRetry?: boolean;
    __retryCount?: number;
  }
}

export default apiClient;
