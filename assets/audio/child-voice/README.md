# V3.3.1 中文神经语音素材

默认使用设备上可用的自然中文语音，区分鼓励和提问。如果安装了已生成的 MP3 包，自动模式优先播放固定训练提示与绘本语音；未匹配的内容使用设备语音。选择指定系统声音可手动绕过音频包。

## 生成音频包（无需网站后端）
使用 Azure Speech 的 zh-CN-XiaoxiaoNeural，按 friendly、cheerful、gentle 风格生成。音频为 AI 合成，不是真人录音。需要独立 Azure Speech 资源，费用与额度由服务商决定。
1. 在可信本地计算机上克隆项目。
2. 在进程环境中安全设置 AZURE_SPEECH_KEY 和 AZURE_SPEECH_REGION（不要写入源码、网页、聊天、命令历史或提交）。
3. 执行 `python scripts/build_child_voice_pack.py --dry-run` 查看固定提示数量。
4. 执行 `python scripts/build_child_voice_pack.py --limit 20` 生成首批音频；试听后按同样方式继续增量生成。
5. 核实服务条款允许公开分发合成音频后，仅提交生成的 assets/audio/child-voice/manifest.json 和 MP3，不提交密钥。

固定公开文本见 assets/audio/child-voice-prompts.json。脚本不读取任何家庭数据、训练记录、姓名或 AI 动态草稿。默认每次最多20条，最多可设置300条；已经生成的文件会跳过。空清单不是已生成语音包。真实服务调用、听感及手机音频播放需验收。
