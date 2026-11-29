#!/bin/bash
# 双击这个文件：重新生成缺氧学习手册网站并推到 GitHub（antece1/oni-guide）。
cd "$(dirname "$0")"
./publish.sh
echo
echo "按回车关闭这个窗口"
read -r _
