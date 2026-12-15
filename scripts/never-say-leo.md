# Never Say LEO
length: 50 s | words: 217 (numbers like 990 are said as several words, so it may run about 55 s)
rule: In this town, every time someone says your name, you fall over. Fall 1,000 times and you're stuck to the floor forever.
loophole: a name nobody can say can't knock you down (the mailman never falls) -> Leo changes his name to one nobody can say, and Jax can't finish him.
cast: Leo (red, main kid), Mia (mia, best friend), Jax (jax, the villain), the mailman (fogg); extras: the teacher (teacher), the old man (gary), Ben, Ivy and Kai (ben, ivy, kai), four kids named Max, a new kid named Leo (theo)
score: 19/22 (no loved one in danger: the danger is Leo's own counter)
other titles: Don't Say It, One Thousand Falls

Longer version of the built-in demo (examples/demo/script.txt). Its five lines are kept word for word.

## Script
In this town, every time someone says your name, you fall over. Fall one thousand times, and you're stuck to the floor forever. That old man has been stuck since 1987. Kids just step over him. Every morning, the teacher calls out names. Ben. Thud. Ivy. Thud. Kai. Thud. Only the mailman never falls. Nobody can say his real name. Leo hated his name. Three letters. Super easy to say. He was already at 990. Ten more, and he'd be stuck forever. His best friend Mia said it all day long. Leo! Leo! Leo! 993. She just really liked his name. So Leo tried a nickname. Call me Max! Four kids named Max fell over. Then Jax found out. Jax was the most popular kid in school, and the meanest. He yelled Leo's name in the lunch line. 994. At the bus stop. 995. During the fire drill, he yelled it four times. 999. One more, and Leo was done. Jax took a giant breath. That's when Leo remembered the mailman. So Leo changed his name to something nobody can say. Jax tried. He tried so hard, he got dizzy and fell over. Leo didn't even wobble. Now Mia yells his old name just for fun. Leo! Leo! Leo! Somewhere, a new kid named Leo fell over.

## Pictures
| sentence | objects | places | actions | engine has it? |
|---|---|---|---|---|
| In this town, every time someone says your name, you fall over. | kids | school_front | a name is called, a kid falls in the first second (fall) | yes |
| Fall one thousand times, and you're stuck to the floor forever. | a kid, sign "1000" | school_hall (floor) | lies flat on the floor (lie) | yes |
| That old man has been stuck since 1987. | old man (gary), sign "SINCE 1987" | school_front (sidewalk) | lie | yes |
| Kids just step over him. | kids, old man | school_front | kids hop over him (hop / jump) | yes |
| Every morning, the teacher calls out names. | teacher, kids in a row | school_front | teacher reads out (pose, point) | yes |
| Ben. Thud. Ivy. Thud. Kai. Thud. | ben, ivy, kai | school_front | each falls on "Thud" (fall) | yes |
| Only the mailman never falls. | mailman (fogg) | school_front | walks past, stays up (walk) | yes |
| Nobody can say his real name. | mailman, sign "MR. XKQWZRTH" | school_front | sign | yes |
| Leo hated his name. | Leo | school_front | angry face | yes |
| Three letters. Super easy to say. | Leo, sign "LEO" | school_front | sign | yes |
| He was already at 990. | Leo, sign "990" | school_hall | sign, shock face | yes |
| Ten more, and he'd be stuck forever. | Leo | school_hall | shock face | yes |
| His best friend Mia said it all day long. | Leo, Mia | school_hall | walk together, Mia talks | yes |
| Leo! Leo! Leo! | Leo, Mia | school_hall | Leo falls three times (fall, get_up) | yes |
| 993. | sign "993" | school_hall | sign | yes |
| She just really liked his name. | Mia | school_hall | love face | yes |
| So Leo tried a nickname. Call me Max! | Leo, sign "MAX" | school_hall | points at himself, waves | yes |
| Four kids named Max fell over. | four extras | school_hall | all fall at once | yes |
| Then Jax found out. | Jax | school_hall | smug face | yes |
| Jax was the most popular kid in school, and the meanest. | Jax + a crowd behind him | school_hall | followers walk with him | yes |
| He yelled Leo's name in the lunch line. 994. | Leo with a tray, lunch lady, Jax, sign "994" | cafeteria | Jax points and yells, Leo falls | yes |
| At the bus stop. 995. | Leo, Jax, school bus, sign "995" | school_front | bus passes, Leo falls | yes |
| During the fire drill, he yelled it four times. 999. | running kids, Jax, Leo, sign "999" | school_hall | crowd runs (followers, gait run), Leo falls four times | yes |
| One more, and Leo was done. | Leo on the floor | school_hall | cry face | yes |
| Jax took a giant breath. | Jax | school_hall | big pose (no puff-up effect yet) | yes (pose only) |
| That's when Leo remembered the mailman. | mailman | school_front | walks past | yes |
| So Leo changed his name to something nobody can say. | Leo, sign "XQZYRWLTH" | school_hall | sign pops in | yes |
| Jax tried. He tried so hard, he got dizzy and fell over. | Jax | school_hall | dizzy face, fall | yes |
| Leo didn't even wobble. | Leo | school_hall | stands, joy face | yes |
| Now Mia yells his old name just for fun. Leo! Leo! Leo! | Mia, Leo | park | Mia yells, Leo laughs and stays up | yes |
| Somewhere, a new kid named Leo fell over. | a different kid (theo) | driveway | falls on the last word | yes |
