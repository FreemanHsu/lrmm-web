package store

// StoryItem is also checked for unbound imports. An inventory flag alone
// cannot make a personal delivery, ingredient or souvenir tradable.
func StoryItem(kind int) bool {
	switch kind {
	case 361, 363, 364, 365, 366, 367, 875, 876, 4410, 4411,
		4419, 4420, 4421, 4422, 4423, 4435, 4436:
		return true
	}
	return false
}

// StoryMaterial returns the last quest using this personal field drop, and
// its carry cap across bag and vault. Quest 5 shows the statuette, 6 takes it.
func StoryMaterial(kind int) (quest, count int) {
	switch kind {
	case 363, 365:
		return 6, 1
	case 367:
		return 7, 1
	case 4410:
		return 132, 6
	case 4411:
		return 133, 2
	case 4436:
		return 144, 1
	}
	return 0, 0
}
