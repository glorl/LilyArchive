StarWarsBassV= \new Voice \relative c'{ 
    \compressEmptyMeasures
    \clef treble 
    \time 4/4 
    \key c \major 
    es8-> r r4 r2 
    \time 6/4 R1.^\markup{\bold{Broadly}}_\markup { \italic "rall." }\bar"||"
    \time 4/4 R1 ^\markup{\bold{Slower}}
    R1*3_\markup { \italic "poco rit." }\bar"||"
    \transpose c g,{\relative c'{
    bes1^\markup{\italic{grave}}\mp 
    ~bes8 c\< (es des f e a cis
    bes8.--\mf) r16 bes,2.->~\break
    bes8 c\< (es des f e a cis\bar"||"
    \time 3/4 bes8.--)\mf r16 bes,2->~
    \time 4/4 bes8 c\< (es des) f (e a cis
    \time 3/4 bes8.--)\mf r16 bes,2->~
    \time 4/4 bes8_\markup{\italic{rall}} c\< (es des) f_\markup{\italic{molto}} (e a cis\break
    \time 3/4 ais8--)\sfz^\markup{\bold{Broadly}} r r4 r 
    \time 4/4 R1
    R1 
    R1 _\markup { \italic "rall." }\bar"||"}}
}
