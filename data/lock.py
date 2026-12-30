"""The three lakes for the March 20, 2027 derby. They stay off every public page until it's over. (Ernesto, December 29, 2026)
Cedar Creek here is the Bourbon County one. Cedar Creek (Garnett) is a different lake and stays up.
To bring them back after March 20: empty LOCK, then put their files back from the commit before this one:
   git checkout b8e3c3f -- docs/lakes docs/app   (and rebuild)"""
LOCK=('bone-creek','cedar-creek','lake-fort-scott')
NAMES=('Bone Creek','Lake Fort Scott','Fort Scott City Lake','Cedar Creek Reservoir')
