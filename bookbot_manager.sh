#!/bin/bash
# Bookbot 管理脚本 - 快捷管理命令

BOOKBOT_DIR="/opt/bookbot"
case "$1" in
    start)
        echo "🚀 启动 Bookbot 服务..."
        cd $BOOKBOT_DIR
        nohup python3 scripts/enterprise.py > data/bookbot.log 2>&1 &
        echo "✅ 服务已启动"
        ;;
    stop)
        echo "🛑 停止 Bookbot 服务..."
        pkill -f enterprise.py
        echo "✅ 服务已停止"
        ;;
    restart)
        echo "🔄 重启 Bookbot 服务..."
        pkill -f enterprise.py
        sleep 2
        cd $BOOKBOT_DIR
        nohup python3 scripts/enterprise.py > data/bookbot.log 2>&1 &
        echo "✅ 服务已重启"
        ;;
    status)
        echo "📊 Bookbot 服务状态:"
        if pgrep -f enterprise.py > /dev/null; then
            echo "✅ 服务运行中"
            ps aux | grep enterprise | grep -v grep
        else
            echo "❌ 服务未运行"
        fi
        ;;
    logs)
        echo "📋 最近日志:"
        tail -30 $BOOKBOT_DIR/data/bookbot.log
        ;;
    health)
        echo "🏥 健康检查:"
        curl -s http://localhost:8080/health
        echo ""
        ;;
    metrics)
        echo "📊 监控指标:"
        curl -s http://localhost:8080/metrics
        echo ""
        ;;
    test)
        echo "🧪 测试搜索功能:"
        cd $BOOKBOT_DIR
        python3 scripts/enterprise.py --test-search "三体"
        ;;
    *)
        echo "Bookbot 管理脚本"
        echo "用法: $0 {start|stop|restart|status|logs|health|metrics|test}"
        ;;
esac