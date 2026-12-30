package economy

// Only the story exchanges grant these items, except the six explicitly
// published personal drops. Sharing a sprite does not share use or sale rules.
func registerStoryItems(register func(int, definition)) {
	for _, item := range []struct {
		id, limit     int
		name, purpose string
	}{
		{361, 1, "金梳子", "艾娃送给你的梳子，留给贝赫鲁的隋拉"},
		{363, 1, "黄金鸟雕像", "先拿给奥丁看，再带给隋拉"},
		{364, 1, "红色眼泪结晶", "隋拉的眼泪，留作树之精灵的信物"},
		{365, 1, "席拉的戒指", "隋拉遗落在芝士堡遗址的戒指"},
		{366, 1, "卡奥斯宝盒", "赫理交给你的宝盒，暂不能打开"},
		{367, 1, "精灵的手套", "拿给罗林克斯平原的赫理"},
		{875, 1, "精炼的命中石", "读碑后的工会奖品，暂不能镶嵌"},
		{876, 1, "精炼的攻击石", "采摘后的工会奖品，暂不能镶嵌"},
		{4410, 6, "控制装置固定板", "波伊的委托，替狄默亚收齐六块"},
		{4411, 2, "输入装置", "波伊的委托，替狄默亚找回两个"},
		{4419, 100, "未熟的香柚", "还太青了，可在香气之树归还"},
		{4420, 100, "熟透的香柚", "摘得太晚了，可在香气之树归还"},
		{4421, 10, "熟的香柚", "香气正浓，集齐十个交给贝乐"},
		{4422, 1, "被封印的箱子", "贝乐的委托，带给米格瑞塔的媞特"},
		{4423, 1, "水果箱子", "农场主的委托，送到黑尔斯波的水果商贩手中"},
		{4435, 1, "合成助手工会认证书", "合成助手工会接纳你的凭证"},
		{4436, 1, "变种大嘴怪的样品", "带给马吉利塔的合成员"},
	} {
		register(item.id, definition{Name: item.name, Limit: item.limit, Description: item.purpose + " · 个人物品，可存仓"})
	}
}
