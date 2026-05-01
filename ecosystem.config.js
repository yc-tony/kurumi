module.exports = {
  apps: [
    {
      name: "kurumi",
      script: "main.py",
      interpreter: ".venv/bin/python",

      // 自動重啟設定
      watch: false,
      autorestart: true,
      max_restarts: 10,
      restart_delay: 5000,

      // 記憶體超過 512MB 自動重啟
      max_memory_restart: "512M",

      // 日誌
      log_date_format: "YYYY-MM-DD HH:mm:ss",
      out_file: "logs/out.log",
      error_file: "logs/error.log",
      merge_logs: true,

      // 環境變數（.env 已由 python-dotenv 自動載入，這裡只放 pm2 層需要的）
      env: {
        NODE_ENV: "production",
      },
    },
  ],
};
