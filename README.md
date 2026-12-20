# AutoDelve

AutoDelve 是《星露谷物语》的自动下矿模组。角色会在普通矿井、骷髅洞穴和姜岛火山中自动采矿、战斗、拾取物品并寻找出口。

## 安装

需要桌面版《星露谷物语》1.6.15 或更高版本，以及 [SMAPI](https://smapi.io/) 4.4.0 或更高版本。

从 [Nexus Mods](https://www.nexusmods.com/stardewvalley/mods/57386) 下载并解压，把 `AutoDelve` 文件夹放进游戏的 `Mods` 目录，通过 SMAPI 启动游戏。

从 AutoStaircase 升级时，先把旧文件夹移出 `Mods`，再将其中的 `config.json` 复制到 `AutoDelve`。

## 下矿

带好工具和补给。模组会使用背包里的楼梯、炸弹和爆炸弹丸。去姜岛火山时记得带浇水壶。

- **`Shift + U`** 开始连续下矿，再按一次停止。移动角色、切换物品或使用工具也能随时接手。
- **`U`** 只去下一层。在骷髅洞穴里会消耗一架楼梯。

默认情况下，连续下矿会在凌晨 1:30 停止，背包会自动打开。**联机时游戏不会暂停，怪物仍会攻击你。**

安装 [Generic Mod Config Menu](https://www.nexusmods.com/stardewvalley/mods/5098) 后，可以在游戏里调整快捷键、收工时间、采矿目标和补给偏好。想禁用炸弹和爆炸弹丸，把「每层爆破次数上限」设为 0 即可。

**背包满时，模组可能会丢掉一整叠新捡到的物品。** 下矿前已有的物品不会被丢弃。可以在对应矿区的「采集与拾取」里，把想保留的物品设为「优先拾取」。

## 许可证

自 2.0.1 起，AutoDelve 采用 [MIT + NO CLAUDE 许可协议（MITNC-1.0）](LICENSE)。第三方代码沿用[各自的许可](THIRD-PARTY-NOTICES.md)。
