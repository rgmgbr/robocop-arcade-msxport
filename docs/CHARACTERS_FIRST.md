# Characters first: the user's direction of 2026-11-15

## The user's words
- "eu nao congelei nada. eu so quero tentar aproximar o maximo possivel da versao original, sempre."
- "lá fizemos um bom trabalho (no robocop 2), aqui os inimigos ainda me frustram perdendo as camadas."
- "se tivermos que sacrificar partes do cenário para que isso nao aconteça seria o ideal, mas eu teria que ver
  como isso ficaria antes primeiro."
- "o robocop nunca pode perder camadas, pois normalmente o jogador está centrado olhando para ele e para os
  inimigos. o cenário é secundário em um gameplay"
- "e ai isso valeria para todos os mapas (desde o 1 até o ultimo), com os inimigos aparecendo sem perder
  camadas e com performance boa em todas as maquinas."

## The rules from now on (every map, 1 to 7)
1. **RoboCop never loses a layer.** The single-layer fallback on crowded lines (PORT_PLAN.md, the sprite budget
   of 2026-11-07, after robocop2's adaptive budget) goes.
2. **The enemies never lose a layer** at run time, and their conversion keeps the arcade's look as far as the
   hardware allows.
3. **The scenery gives way.** Palette entries, and other parts if needed, go to the characters.
   - "Frozen" in earlier briefs and memory now means "approved": a change needs a preview and the user's yes.
   - The title screen stays as it is ("NAO MEXA NISSO").
4. **Good speed on every machine,** the V9938 MSX2 included.
5. **Preview first.** The user sees the scenery and the characters (the arcade, the MSX today, the proposal)
   before any of it is built in.

## Why the enemies lose more here than in robocop2 (the facts)
- **The same technique** in both ports: RoboCop at most 5 sprites a line (RC_CAP), an enemy at most 3 (BOB_CAP), OR
  pairs (robocop2/docs/MSX_ARCHITECTURE.md; PORT_PLAN.md 2026-11-07).
- **Colours.**
  - The Amiga's ROBOCOP 2 draws its scenery and its enemies with one 16-colour playfield
    (robocop2/docs/AMIGA_ANALYSIS.md). That is SCREEN 5's own limit.
  - The arcade shows 107-133 colours at once (docs/ARCADE_ANALYSIS.md).
  - Each map's 16 entries were fitted to the scenery first. Stage 1's palette, for instance, has none of the
    thugs' olive and orange tones: the nearest are 19-28 CIELAB away (PORT_PLAN.md 2026-11-07).
- **Size.** An arcade thug takes 10.8-11.3 sprites a picture (types $01 and $2B); robocop2's enemies take 5.2 on
  average. Under the same 3 a line, fewer OR pairs fit a line.
- **Count.** robocop2 shows one enemy at a time. The arcade puts hostages, several enemy types, RoboCop's 3 shots
  and the enemies' bullets on the same lines.
- **The line budget.** RoboCop's 5 and an enemy's 3 make 8. A shot or a bullet on those lines overflows, and
  today RoboCop's OR layers drop.

## The study (after b4d; one fresh agent; no change to the build)
1. **Measure each map** (1, 2, 3 and 5 are converted; the others from the arcade's data):
   - where and how often RoboCop and the enemies lose layers today (the gate's runs: RoboCop's fallback
     pictures, the enemies' cuts);
   - each character's colour distance to the arcade with today's palettes.
2. **From MAME's records:** what shares lines with RoboCop and the enemies (shots, bullets, hostages, other
   enemies), how often, and how many.
3. **Propose, map by map:**
   - a palette with entries kept for the characters, the rest fitted to the scenery. RoboCop's entries could
     sit at the same indices in every map, so that one conversion of his serves all;
   - a sprite plan that never drops a layer. For example: draw the shots and the enemies' bullets with the VDP
     like the grenade, or re-convert the characters to fewer sprites a line once the palette has their
     colours;
   - for each, the VDP time and the speed on the V9938, the V9958 and the turbo R.
4. **Previews,** maps 1 and 2 first: the scenery, RoboCop and each enemy type, each as the arcade, the MSX today
   and the proposal, and pictures in the scene.
5. **The cost** of building it for maps 1-7, and the order.

## Also asked on 2026-11-15
- **The texts between maps.** The user: "existe um texto ou algo entre um mapa e outro quando o jogador passa de
  nível no arcade. isso ainda também nao foi implementado". MAP2_TRUTH has them:
  - ST-01: each round's typed text;
  - EN-04: "ROBOCOP upholds the law." / "Order is maintained." / BONUS 20000 / "Standby for next call.";
  - EN-05: the bonus round.
  They are b6's work, apart from EN-05 (the bonus round), which comes later.
