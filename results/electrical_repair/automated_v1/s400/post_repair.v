module s400_bench (CLR,
    FM,
    GRN1,
    GRN2,
    RED1,
    YLW2,
    TEST,
    YLW1,
    RED2,
    blif_clk_net,
    blif_reset_net);
 input CLR;
 input FM;
 output GRN1;
 output GRN2;
 output RED1;
 output YLW2;
 input TEST;
 output YLW1;
 output RED2;
 input blif_clk_net;
 input blif_reset_net;

 wire C3_Q0;
 wire C3_Q1;
 wire C3_Q2;
 wire C3_Q3;
 wire net1;
 wire net2;
 wire FML;
 wire OLATCHVUC_5;
 wire OLATCHVUC_6;
 wire OLATCH_FEL;
 wire OLATCH_G1L;
 wire OLATCH_G2L;
 wire OLATCH_R1L;
 wire OLATCH_Y2L;
 wire net3;
 wire TESTL;
 wire UC_10;
 wire UC_11;
 wire UC_16;
 wire UC_17;
 wire UC_18;
 wire UC_19;
 wire UC_8;
 wire UC_9;
 wire _001_;
 wire _003_;
 wire _005_;
 wire _007_;
 wire _011_;
 wire _015_;
 wire _016_;
 wire _017_;
 wire _018_;
 wire _019_;
 wire _020_;
 wire _023_;
 wire _025_;
 wire _027_;
 wire _029_;
 wire _031_;
 wire _033_;
 wire _035_;
 wire _037_;
 wire _039_;
 wire _040_;
 wire _050_;
 wire _051_;
 wire _052_;
 wire _053_;
 wire _054_;
 wire _055_;
 wire _056_;
 wire _057_;
 wire _058_;
 wire _059_;
 wire _060_;
 wire _061_;
 wire _062_;
 wire _063_;
 wire _064_;
 wire _065_;
 wire _066_;
 wire _067_;
 wire _068_;
 wire _069_;
 wire _070_;
 wire _072_;
 wire _073_;
 wire _074_;
 wire _075_;
 wire _076_;
 wire _077_;
 wire _078_;
 wire _079_;
 wire _080_;
 wire _081_;
 wire _082_;
 wire _083_;
 wire _084_;
 wire _085_;
 wire _086_;
 wire _087_;
 wire _088_;
 wire _089_;
 wire _090_;
 wire _091_;
 wire _092_;
 wire _093_;
 wire _094_;
 wire _095_;
 wire _096_;
 wire _097_;
 wire _098_;
 wire _099_;
 wire _100_;
 wire _101_;
 wire _102_;
 wire _103_;
 wire _104_;
 wire _105_;
 wire _106_;
 wire _107_;
 wire _108_;
 wire _109_;
 wire _110_;
 wire _111_;
 wire _112_;
 wire _113_;
 wire _114_;
 wire _115_;
 wire _116_;
 wire _117_;
 wire _118_;
 wire _119_;
 wire _120_;
 wire _121_;
 wire _122_;
 wire _123_;
 wire _124_;
 wire _125_;
 wire _126_;
 wire _127_;
 wire _128_;
 wire _129_;
 wire _130_;
 wire _131_;
 wire _132_;
 wire _133_;
 wire _248_;
 wire _249_;
 wire _250_;
 wire _251_;
 wire _252_;
 wire _253_;
 wire _254_;
 wire _255_;
 wire _256_;
 wire _257_;
 wire _258_;
 wire _259_;
 wire _260_;
 wire _261_;
 wire _262_;
 wire _263_;
 wire _264_;
 wire _265_;
 wire _266_;
 wire _267_;
 wire _268_;
 wire net4;

 INV_X1 _301_ (.A(net1),
    .ZN(_110_));
 INV_X1 _302_ (.A(OLATCH_FEL),
    .ZN(_111_));
 INV_X1 _303_ (.A(C3_Q1),
    .ZN(_112_));
 INV_X1 _304_ (.A(FML),
    .ZN(_113_));
 INV_X1 _305_ (.A(C3_Q3),
    .ZN(_114_));
 INV_X1 _306_ (.A(_248_),
    .ZN(_115_));
 INV_X1 _307_ (.A(_256_),
    .ZN(_116_));
 INV_X1 _308_ (.A(TESTL),
    .ZN(_117_));
 INV_X1 _309_ (.A(UC_19),
    .ZN(_118_));
 INV_X1 _310_ (.A(_250_),
    .ZN(_119_));
 INV_X1 _311_ (.A(net4),
    .ZN(_050_));
 NAND2_X1 _312_ (.A1(_112_),
    .A2(C3_Q0),
    .ZN(_120_));
 NOR2_X1 _313_ (.A1(FML),
    .A2(C3_Q3),
    .ZN(_121_));
 NAND3_X1 _314_ (.A1(_112_),
    .A2(C3_Q0),
    .A3(_121_),
    .ZN(_122_));
 NAND4_X1 _315_ (.A1(_112_),
    .A2(C3_Q0),
    .A3(C3_Q2),
    .A4(_121_),
    .ZN(_123_));
 NOR2_X1 _316_ (.A1(net1),
    .A2(_111_),
    .ZN(_124_));
 NAND2_X1 _317_ (.A1(_123_),
    .A2(_124_),
    .ZN(_125_));
 NAND2_X1 _318_ (.A1(_112_),
    .A2(_251_),
    .ZN(_126_));
 NOR4_X1 _319_ (.A1(net1),
    .A2(_113_),
    .A3(_249_),
    .A4(_126_),
    .ZN(_127_));
 AOI21_X1 _320_ (.A(_127_),
    .B1(_124_),
    .B2(_123_),
    .ZN(_128_));
 INV_X1 _321_ (.A(_128_),
    .ZN(_016_));
 NOR3_X1 _322_ (.A1(net1),
    .A2(_113_),
    .A3(C3_Q3),
    .ZN(_129_));
 NOR2_X1 _323_ (.A1(net1),
    .A2(C3_Q2),
    .ZN(_130_));
 OAI22_X1 _324_ (.A1(C3_Q3),
    .A2(C3_Q2),
    .B1(_129_),
    .B2(_130_),
    .ZN(_131_));
 OAI21_X1 _325_ (.A(_125_),
    .B1(_126_),
    .B2(_131_),
    .ZN(_132_));
 OAI21_X1 _326_ (.A(_132_),
    .B1(_128_),
    .B2(_253_),
    .ZN(_040_));
 NAND2_X1 _327_ (.A1(_110_),
    .A2(C3_Q2),
    .ZN(_133_));
 OAI21_X1 _328_ (.A(_133_),
    .B1(_111_),
    .B2(net1),
    .ZN(_072_));
 NOR4_X1 _329_ (.A1(net1),
    .A2(C3_Q1),
    .A3(C3_Q0),
    .A4(_248_),
    .ZN(_073_));
 OAI22_X1 _330_ (.A1(_253_),
    .A2(_128_),
    .B1(_072_),
    .B2(_073_),
    .ZN(_015_));
 NOR3_X1 _331_ (.A1(UC_9),
    .A2(UC_10),
    .A3(UC_11),
    .ZN(_074_));
 OR3_X1 _332_ (.A1(UC_9),
    .A2(UC_10),
    .A3(UC_11),
    .ZN(_075_));
 AOI21_X1 _333_ (.A(TESTL),
    .B1(_075_),
    .B2(_116_),
    .ZN(_076_));
 OAI21_X1 _334_ (.A(_117_),
    .B1(_074_),
    .B2(_256_),
    .ZN(_077_));
 NAND2_X1 _335_ (.A1(UC_19),
    .A2(_077_),
    .ZN(_078_));
 OAI21_X1 _336_ (.A(_253_),
    .B1(_254_),
    .B2(_078_),
    .ZN(_079_));
 NOR3_X1 _337_ (.A1(UC_17),
    .A2(UC_18),
    .A3(UC_19),
    .ZN(_080_));
 NOR2_X1 _338_ (.A1(_252_),
    .A2(_080_),
    .ZN(_081_));
 NAND2_X1 _339_ (.A1(_077_),
    .A2(_081_),
    .ZN(_082_));
 AOI21_X1 _340_ (.A(net1),
    .B1(_077_),
    .B2(_081_),
    .ZN(_083_));
 OR4_X1 _341_ (.A1(_253_),
    .A2(_254_),
    .A3(_118_),
    .A4(_076_),
    .ZN(_084_));
 AND3_X1 _342_ (.A1(_079_),
    .A2(_083_),
    .A3(_084_),
    .ZN(_031_));
 NOR2_X1 _343_ (.A1(C3_Q0),
    .A2(C3_Q3),
    .ZN(_085_));
 AOI211_X1 _344_ (.A(net1),
    .B(_085_),
    .C1(C3_Q0),
    .C2(_112_),
    .ZN(_086_));
 NOR2_X1 _345_ (.A1(_072_),
    .A2(_086_),
    .ZN(_018_));
 AND3_X1 _346_ (.A1(C3_Q0),
    .A2(_077_),
    .A3(_081_),
    .ZN(_087_));
 AND2_X1 _347_ (.A1(_119_),
    .A2(_087_),
    .ZN(_088_));
 NAND4_X1 _348_ (.A1(C3_Q0),
    .A2(_119_),
    .A3(_077_),
    .A4(_081_),
    .ZN(_089_));
 OAI21_X1 _349_ (.A(_115_),
    .B1(_126_),
    .B2(C3_Q2),
    .ZN(_090_));
 OAI21_X1 _350_ (.A(_110_),
    .B1(_082_),
    .B2(_090_),
    .ZN(_091_));
 XNOR2_X1 _351_ (.A(_249_),
    .B(_089_),
    .ZN(_092_));
 NOR2_X1 _352_ (.A1(_091_),
    .A2(_092_),
    .ZN(_005_));
 XNOR2_X1 _353_ (.A(TESTL),
    .B(net3),
    .ZN(_093_));
 NOR2_X1 _354_ (.A1(net1),
    .A2(_093_),
    .ZN(_023_));
 OAI21_X1 _355_ (.A(_110_),
    .B1(_256_),
    .B2(_074_),
    .ZN(_094_));
 AOI21_X1 _356_ (.A(UC_9),
    .B1(UC_10),
    .B2(UC_11),
    .ZN(_095_));
 NAND3_X1 _357_ (.A1(UC_9),
    .A2(UC_10),
    .A3(UC_11),
    .ZN(_096_));
 OAI211_X1 _358_ (.A(_110_),
    .B(_096_),
    .C1(_074_),
    .C2(_256_),
    .ZN(_097_));
 NOR2_X1 _359_ (.A1(_095_),
    .A2(_097_),
    .ZN(_039_));
 NAND2_X1 _360_ (.A1(_078_),
    .A2(_083_),
    .ZN(_098_));
 AOI21_X1 _361_ (.A(_098_),
    .B1(_076_),
    .B2(_118_),
    .ZN(_035_));
 OAI21_X1 _362_ (.A(_114_),
    .B1(C3_Q0),
    .B2(C3_Q1),
    .ZN(_099_));
 AOI221_X1 _363_ (.A(_133_),
    .B1(_099_),
    .B2(FML),
    .C1(_122_),
    .C2(OLATCH_FEL),
    .ZN(_017_));
 NOR2_X1 _364_ (.A1(UC_11),
    .A2(_094_),
    .ZN(_027_));
 OAI21_X1 _365_ (.A(_083_),
    .B1(_078_),
    .B2(_254_),
    .ZN(_100_));
 AOI21_X1 _366_ (.A(_100_),
    .B1(_078_),
    .B2(_254_),
    .ZN(_033_));
 AOI21_X1 _367_ (.A(C3_Q0),
    .B1(_077_),
    .B2(_081_),
    .ZN(_101_));
 NOR3_X1 _368_ (.A1(_087_),
    .A2(_091_),
    .A3(_101_),
    .ZN(_001_));
 AND4_X1 _369_ (.A1(_111_),
    .A2(C3_Q0),
    .A3(_119_),
    .A4(_130_),
    .ZN(_020_));
 XNOR2_X1 _370_ (.A(FML),
    .B(net2),
    .ZN(_102_));
 NOR2_X1 _371_ (.A1(net1),
    .A2(_102_),
    .ZN(_011_));
 AOI21_X1 _372_ (.A(_094_),
    .B1(_096_),
    .B2(_256_),
    .ZN(_037_));
 NOR2_X1 _373_ (.A1(_119_),
    .A2(_087_),
    .ZN(_103_));
 NOR3_X1 _374_ (.A1(_088_),
    .A2(_091_),
    .A3(_103_),
    .ZN(_003_));
 OAI21_X1 _375_ (.A(_115_),
    .B1(_089_),
    .B2(_249_),
    .ZN(_104_));
 OR3_X1 _376_ (.A1(_249_),
    .A2(_115_),
    .A3(_089_),
    .ZN(_105_));
 AOI21_X1 _377_ (.A(_091_),
    .B1(_104_),
    .B2(_105_),
    .ZN(_007_));
 AOI21_X1 _378_ (.A(C3_Q2),
    .B1(_120_),
    .B2(C3_Q3),
    .ZN(_106_));
 AOI21_X1 _379_ (.A(net1),
    .B1(_268_),
    .B2(_106_),
    .ZN(_107_));
 INV_X1 _380_ (.A(_107_),
    .ZN(_019_));
 OAI211_X1 _381_ (.A(_110_),
    .B(_256_),
    .C1(UC_11),
    .C2(UC_10),
    .ZN(_108_));
 AOI21_X1 _382_ (.A(_108_),
    .B1(UC_11),
    .B2(UC_10),
    .ZN(_025_));
 XOR2_X1 _383_ (.A(_252_),
    .B(_084_),
    .Z(_109_));
 AND2_X1 _384_ (.A1(_083_),
    .A2(_109_),
    .ZN(_029_));
 INV_X1 _385_ (.A(net4),
    .ZN(_051_));
 INV_X1 _386_ (.A(net4),
    .ZN(_052_));
 INV_X1 _387_ (.A(net4),
    .ZN(_053_));
 INV_X1 _388_ (.A(net4),
    .ZN(_054_));
 INV_X1 _389_ (.A(net4),
    .ZN(_055_));
 INV_X1 _390_ (.A(net4),
    .ZN(_056_));
 INV_X1 _391_ (.A(net4),
    .ZN(_057_));
 INV_X1 _392_ (.A(net4),
    .ZN(_058_));
 INV_X1 _393_ (.A(net4),
    .ZN(_059_));
 INV_X1 _394_ (.A(net4),
    .ZN(_060_));
 INV_X1 _395_ (.A(net4),
    .ZN(_061_));
 INV_X1 _396_ (.A(net4),
    .ZN(_062_));
 INV_X1 _397_ (.A(net4),
    .ZN(_063_));
 INV_X1 _398_ (.A(net4),
    .ZN(_064_));
 INV_X1 _399_ (.A(net4),
    .ZN(_065_));
 INV_X1 _400_ (.A(net4),
    .ZN(_066_));
 INV_X1 _401_ (.A(net4),
    .ZN(_067_));
 INV_X1 _402_ (.A(net4),
    .ZN(_068_));
 INV_X1 _403_ (.A(net4),
    .ZN(_069_));
 INV_X1 _404_ (.A(net4),
    .ZN(_070_));
 DFFR_X1 _405_ (.D(_027_),
    .RN(_050_),
    .CK(blif_clk_net),
    .Q(UC_11),
    .QN(_259_));
 DFFR_X1 _406_ (.D(_025_),
    .RN(_051_),
    .CK(blif_clk_net),
    .Q(UC_10),
    .QN(_258_));
 DFFR_X1 _407_ (.D(_039_),
    .RN(_052_),
    .CK(blif_clk_net),
    .Q(UC_9),
    .QN(_257_));
 DFFR_X1 _408_ (.D(_037_),
    .RN(_053_),
    .CK(blif_clk_net),
    .Q(UC_8),
    .QN(_256_));
 DFFR_X1 _409_ (.D(_035_),
    .RN(_054_),
    .CK(blif_clk_net),
    .Q(UC_19),
    .QN(_255_));
 DFFR_X1 _410_ (.D(_033_),
    .RN(_055_),
    .CK(blif_clk_net),
    .Q(UC_18),
    .QN(_254_));
 DFFR_X1 _411_ (.D(_031_),
    .RN(_056_),
    .CK(blif_clk_net),
    .Q(UC_17),
    .QN(_253_));
 DFFR_X1 _412_ (.D(_029_),
    .RN(_057_),
    .CK(blif_clk_net),
    .Q(UC_16),
    .QN(_252_));
 DFFR_X1 _413_ (.D(_001_),
    .RN(_058_),
    .CK(blif_clk_net),
    .Q(C3_Q0),
    .QN(_251_));
 DFFR_X1 _414_ (.D(_003_),
    .RN(_059_),
    .CK(blif_clk_net),
    .Q(C3_Q1),
    .QN(_250_));
 DFFR_X1 _415_ (.D(_005_),
    .RN(_060_),
    .CK(blif_clk_net),
    .Q(C3_Q2),
    .QN(_249_));
 DFFR_X1 _416_ (.D(_007_),
    .RN(_061_),
    .CK(blif_clk_net),
    .Q(C3_Q3),
    .QN(_248_));
 DFFR_X1 _417_ (.D(_016_),
    .RN(_062_),
    .CK(blif_clk_net),
    .Q(OLATCH_FEL),
    .QN(_268_));
 DFFR_X1 _418_ (.D(_017_),
    .RN(_063_),
    .CK(blif_clk_net),
    .Q(OLATCH_G1L),
    .QN(_267_));
 DFFR_X1 _419_ (.D(_018_),
    .RN(_064_),
    .CK(blif_clk_net),
    .Q(OLATCH_G2L),
    .QN(_266_));
 DFFR_X1 _420_ (.D(_019_),
    .RN(_065_),
    .CK(blif_clk_net),
    .Q(OLATCH_R1L),
    .QN(_265_));
 DFFR_X1 _421_ (.D(_015_),
    .RN(_066_),
    .CK(blif_clk_net),
    .Q(OLATCHVUC_5),
    .QN(_264_));
 DFFR_X1 _422_ (.D(_040_),
    .RN(_067_),
    .CK(blif_clk_net),
    .Q(OLATCHVUC_6),
    .QN(_263_));
 DFFR_X1 _423_ (.D(_020_),
    .RN(_068_),
    .CK(blif_clk_net),
    .Q(OLATCH_Y2L),
    .QN(_262_));
 DFFR_X1 _424_ (.D(_011_),
    .RN(_069_),
    .CK(blif_clk_net),
    .Q(FML),
    .QN(_261_));
 DFFR_X1 _425_ (.D(_023_),
    .RN(_070_),
    .CK(blif_clk_net),
    .Q(TESTL),
    .QN(_260_));
 BUF_X1 input1 (.A(CLR),
    .Z(net1));
 BUF_X1 input2 (.A(FM),
    .Z(net2));
 BUF_X1 input3 (.A(TEST),
    .Z(net3));
 BUF_X1 input4 (.A(blif_reset_net),
    .Z(net4));
 assign GRN1 = OLATCH_G1L;
 assign GRN2 = OLATCH_G2L;
 assign RED1 = OLATCH_R1L;
 assign YLW2 = OLATCH_Y2L;
 assign YLW1 = _263_;
 assign RED2 = _264_;
endmodule
