module s344_bench (A0,
    A1,
    A2,
    A3,
    B0,
    B1,
    B2,
    B3,
    START,
    CNTVCO2,
    CNTVCON2,
    READY,
    P7,
    P6,
    P5,
    P4,
    P3,
    P2,
    P1,
    P0,
    blif_clk_net,
    blif_reset_net);
 input A0;
 input A1;
 input A2;
 input A3;
 input B0;
 input B1;
 input B2;
 input B3;
 input START;
 output CNTVCO2;
 output CNTVCON2;
 output READY;
 output P7;
 output P6;
 output P5;
 output P4;
 output P3;
 output P2;
 output P1;
 output P0;
 input blif_clk_net;
 input blif_reset_net;

 wire net1;
 wire net2;
 wire net3;
 wire net4;
 wire ACVQN0;
 wire ACVQN1;
 wire ACVQN2;
 wire ACVQN3;
 wire AX0;
 wire AX1;
 wire AX2;
 wire AX3;
 wire net5;
 wire net6;
 wire net7;
 wire net8;
 wire CT0;
 wire CT1;
 wire CT2;
 wire MRVQN0;
 wire MRVQN1;
 wire MRVQN2;
 wire MRVQN3;
 wire net9;
 wire _063_;
 wire _064_;
 wire _065_;
 wire _066_;
 wire _071_;
 wire _072_;
 wire _073_;
 wire _074_;
 wire _083_;
 wire _084_;
 wire _085_;
 wire _086_;
 wire _087_;
 wire _091_;
 wire _092_;
 wire _093_;
 wire _094_;
 wire _099_;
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
 wire _134_;
 wire _135_;
 wire _136_;
 wire _137_;
 wire _138_;
 wire _139_;
 wire _140_;
 wire _141_;
 wire _142_;
 wire _143_;
 wire _144_;
 wire _145_;
 wire _146_;
 wire _147_;
 wire _148_;
 wire _149_;
 wire _150_;
 wire _151_;
 wire _152_;
 wire _153_;
 wire _154_;
 wire _155_;
 wire _156_;
 wire _157_;
 wire _158_;
 wire _159_;
 wire _160_;
 wire _161_;
 wire _162_;
 wire _163_;
 wire _164_;
 wire _165_;
 wire _166_;
 wire _167_;
 wire _168_;
 wire _169_;
 wire _170_;
 wire _171_;
 wire _172_;
 wire _173_;
 wire _174_;
 wire _175_;
 wire _176_;
 wire _177_;
 wire _178_;
 wire _179_;
 wire _180_;
 wire _181_;
 wire _182_;
 wire _183_;
 wire net10;

 INV_X1 _208_ (.A(ACVQN1),
    .ZN(_140_));
 INV_X1 _209_ (.A(CT1),
    .ZN(_141_));
 INV_X1 _210_ (.A(_169_),
    .ZN(_142_));
 INV_X1 _211_ (.A(AX0),
    .ZN(_143_));
 INV_X1 _212_ (.A(MRVQN0),
    .ZN(_144_));
 INV_X1 _213_ (.A(AX1),
    .ZN(_145_));
 INV_X1 _214_ (.A(net10),
    .ZN(_105_));
 NOR3_X1 _215_ (.A1(CT1),
    .A2(CT0),
    .A3(_142_),
    .ZN(_146_));
 INV_X1 _216_ (.A(_146_),
    .ZN(_147_));
 MUX2_X1 _217_ (.A(AX2),
    .B(net3),
    .S(_146_),
    .Z(_073_));
 MUX2_X1 _218_ (.A(AX3),
    .B(net4),
    .S(_146_),
    .Z(_074_));
 MUX2_X1 _219_ (.A(AX0),
    .B(net1),
    .S(_146_),
    .Z(_071_));
 NAND3_X1 _220_ (.A1(CT2),
    .A2(_141_),
    .A3(CT0),
    .ZN(_148_));
 INV_X1 _221_ (.A(_148_),
    .ZN(_099_));
 MUX2_X1 _222_ (.A(AX1),
    .B(net2),
    .S(_146_),
    .Z(_072_));
 NAND2_X1 _223_ (.A1(_147_),
    .A2(_148_),
    .ZN(_149_));
 NOR2_X1 _224_ (.A1(MRVQN1),
    .A2(_148_),
    .ZN(_150_));
 AOI21_X1 _225_ (.A(_150_),
    .B1(_148_),
    .B2(net6),
    .ZN(_151_));
 MUX2_X1 _226_ (.A(MRVQN2),
    .B(_151_),
    .S(_149_),
    .Z(_092_));
 NAND2_X1 _227_ (.A1(AX3),
    .A2(_144_),
    .ZN(_152_));
 NAND2_X1 _228_ (.A1(AX2),
    .A2(_144_),
    .ZN(_153_));
 NAND2_X1 _229_ (.A1(AX0),
    .A2(_144_),
    .ZN(_154_));
 NOR3_X1 _230_ (.A1(_143_),
    .A2(ACVQN0),
    .A3(MRVQN0),
    .ZN(_155_));
 AOI21_X1 _231_ (.A(_155_),
    .B1(AX1),
    .B2(_144_),
    .ZN(_156_));
 NOR4_X1 _232_ (.A1(_143_),
    .A2(ACVQN0),
    .A3(MRVQN0),
    .A4(_145_),
    .ZN(_157_));
 NOR2_X1 _233_ (.A1(_174_),
    .A2(_157_),
    .ZN(_158_));
 OAI21_X1 _234_ (.A(_153_),
    .B1(_156_),
    .B2(_158_),
    .ZN(_159_));
 NOR3_X1 _235_ (.A1(_153_),
    .A2(_156_),
    .A3(_158_),
    .ZN(_160_));
 OAI21_X1 _236_ (.A(_159_),
    .B1(_160_),
    .B2(_173_),
    .ZN(_161_));
 AND2_X1 _237_ (.A1(_152_),
    .A2(_161_),
    .ZN(_162_));
 NAND2_X1 _238_ (.A1(_152_),
    .A2(_161_),
    .ZN(_163_));
 OR2_X1 _239_ (.A1(_152_),
    .A2(_161_),
    .ZN(_164_));
 OAI21_X1 _240_ (.A(ACVQN3),
    .B1(_152_),
    .B2(_161_),
    .ZN(_165_));
 AND2_X1 _241_ (.A1(_163_),
    .A2(_165_),
    .ZN(_166_));
 AOI21_X1 _242_ (.A(net9),
    .B1(_149_),
    .B2(ACVQN3),
    .ZN(_167_));
 OAI21_X1 _243_ (.A(_167_),
    .B1(_166_),
    .B2(_149_),
    .ZN(_066_));
 NOR2_X1 _244_ (.A1(MRVQN2),
    .A2(_148_),
    .ZN(_168_));
 AOI21_X1 _245_ (.A(_168_),
    .B1(_148_),
    .B2(net7),
    .ZN(_121_));
 MUX2_X1 _246_ (.A(MRVQN3),
    .B(_121_),
    .S(_149_),
    .Z(_093_));
 AOI21_X1 _247_ (.A(net9),
    .B1(_148_),
    .B2(CT0),
    .ZN(_085_));
 NAND2_X1 _248_ (.A1(_159_),
    .A2(_161_),
    .ZN(_122_));
 NOR2_X1 _249_ (.A1(_160_),
    .A2(_161_),
    .ZN(_123_));
 AOI21_X1 _250_ (.A(_123_),
    .B1(_122_),
    .B2(ACVQN2),
    .ZN(_124_));
 AOI21_X1 _251_ (.A(net9),
    .B1(_149_),
    .B2(ACVQN1),
    .ZN(_125_));
 OAI21_X1 _252_ (.A(_125_),
    .B1(_124_),
    .B2(_149_),
    .ZN(_064_));
 NAND2_X1 _253_ (.A1(CT1),
    .A2(CT0),
    .ZN(_126_));
 NOR2_X1 _254_ (.A1(_169_),
    .A2(_126_),
    .ZN(_083_));
 INV_X1 _255_ (.A(_083_),
    .ZN(_084_));
 AND2_X1 _256_ (.A1(_169_),
    .A2(_126_),
    .ZN(_127_));
 NOR3_X1 _257_ (.A1(net9),
    .A2(_083_),
    .A3(_127_),
    .ZN(_087_));
 AOI21_X1 _258_ (.A(CT1),
    .B1(CT0),
    .B2(_148_),
    .ZN(_128_));
 AOI211_X1 _259_ (.A(net9),
    .B(_128_),
    .C1(CT1),
    .C2(CT0),
    .ZN(_086_));
 AOI211_X1 _260_ (.A(_156_),
    .B(_158_),
    .C1(_157_),
    .C2(_140_),
    .ZN(_129_));
 AOI21_X1 _261_ (.A(_129_),
    .B1(_156_),
    .B2(ACVQN1),
    .ZN(_130_));
 AOI21_X1 _262_ (.A(net9),
    .B1(_149_),
    .B2(ACVQN0),
    .ZN(_131_));
 OAI21_X1 _263_ (.A(_131_),
    .B1(_130_),
    .B2(_149_),
    .ZN(_063_));
 XNOR2_X1 _264_ (.A(_175_),
    .B(_154_),
    .ZN(_132_));
 NAND2_X1 _265_ (.A1(net8),
    .A2(_148_),
    .ZN(_133_));
 OAI211_X1 _266_ (.A(_149_),
    .B(_133_),
    .C1(MRVQN3),
    .C2(_148_),
    .ZN(_134_));
 OAI21_X1 _267_ (.A(_134_),
    .B1(_132_),
    .B2(_149_),
    .ZN(_094_));
 NOR2_X1 _268_ (.A1(MRVQN0),
    .A2(_148_),
    .ZN(_135_));
 AOI21_X1 _269_ (.A(_135_),
    .B1(_148_),
    .B2(net5),
    .ZN(_136_));
 MUX2_X1 _270_ (.A(MRVQN1),
    .B(_136_),
    .S(_149_),
    .Z(_091_));
 AOI21_X1 _271_ (.A(ACVQN3),
    .B1(_163_),
    .B2(_164_),
    .ZN(_137_));
 OAI211_X1 _272_ (.A(_147_),
    .B(_148_),
    .C1(_162_),
    .C2(_165_),
    .ZN(_138_));
 AOI21_X1 _273_ (.A(net9),
    .B1(_149_),
    .B2(ACVQN2),
    .ZN(_139_));
 OAI21_X1 _274_ (.A(_139_),
    .B1(_138_),
    .B2(_137_),
    .ZN(_065_));
 INV_X1 _275_ (.A(net10),
    .ZN(_106_));
 INV_X1 _276_ (.A(net10),
    .ZN(_107_));
 INV_X1 _277_ (.A(net10),
    .ZN(_108_));
 INV_X1 _278_ (.A(net10),
    .ZN(_109_));
 INV_X1 _279_ (.A(net10),
    .ZN(_110_));
 INV_X1 _280_ (.A(net10),
    .ZN(_111_));
 INV_X1 _281_ (.A(net10),
    .ZN(_112_));
 INV_X1 _282_ (.A(net10),
    .ZN(_113_));
 INV_X1 _283_ (.A(net10),
    .ZN(_114_));
 INV_X1 _284_ (.A(net10),
    .ZN(_115_));
 INV_X1 _285_ (.A(net10),
    .ZN(_116_));
 INV_X1 _286_ (.A(net10),
    .ZN(_117_));
 INV_X1 _287_ (.A(net10),
    .ZN(_118_));
 INV_X1 _288_ (.A(net10),
    .ZN(_119_));
 DFFR_X1 _289_ (.D(_071_),
    .RN(_105_),
    .CK(blif_clk_net),
    .Q(AX0),
    .QN(_183_));
 DFFR_X1 _290_ (.D(_072_),
    .RN(_106_),
    .CK(blif_clk_net),
    .Q(AX1),
    .QN(_182_));
 DFFR_X1 _291_ (.D(_073_),
    .RN(_107_),
    .CK(blif_clk_net),
    .Q(AX2),
    .QN(_181_));
 DFFR_X1 _292_ (.D(_074_),
    .RN(_108_),
    .CK(blif_clk_net),
    .Q(AX3),
    .QN(_180_));
 DFFR_X1 _293_ (.D(_091_),
    .RN(_109_),
    .CK(blif_clk_net),
    .Q(MRVQN0),
    .QN(_179_));
 DFFR_X1 _294_ (.D(_092_),
    .RN(_110_),
    .CK(blif_clk_net),
    .Q(MRVQN1),
    .QN(_178_));
 DFFR_X1 _295_ (.D(_093_),
    .RN(_111_),
    .CK(blif_clk_net),
    .Q(MRVQN2),
    .QN(_177_));
 DFFR_X1 _296_ (.D(_094_),
    .RN(_112_),
    .CK(blif_clk_net),
    .Q(MRVQN3),
    .QN(_176_));
 DFFR_X1 _297_ (.D(_063_),
    .RN(_113_),
    .CK(blif_clk_net),
    .Q(ACVQN0),
    .QN(_175_));
 DFFR_X1 _298_ (.D(_064_),
    .RN(_114_),
    .CK(blif_clk_net),
    .Q(ACVQN1),
    .QN(_174_));
 DFFR_X1 _299_ (.D(_065_),
    .RN(_115_),
    .CK(blif_clk_net),
    .Q(ACVQN2),
    .QN(_173_));
 DFFR_X1 _300_ (.D(_066_),
    .RN(_116_),
    .CK(blif_clk_net),
    .Q(ACVQN3),
    .QN(_172_));
 DFFR_X1 _301_ (.D(_085_),
    .RN(_117_),
    .CK(blif_clk_net),
    .Q(CT0),
    .QN(_171_));
 DFFR_X1 _302_ (.D(_086_),
    .RN(_118_),
    .CK(blif_clk_net),
    .Q(CT1),
    .QN(_170_));
 DFFR_X1 _303_ (.D(_087_),
    .RN(_119_),
    .CK(blif_clk_net),
    .Q(CT2),
    .QN(_169_));
 BUF_X1 input1 (.A(A0),
    .Z(net1));
 BUF_X1 input10 (.A(blif_reset_net),
    .Z(net10));
 BUF_X1 input2 (.A(A1),
    .Z(net2));
 BUF_X1 input3 (.A(A2),
    .Z(net3));
 BUF_X1 input4 (.A(A3),
    .Z(net4));
 BUF_X1 input5 (.A(B0),
    .Z(net5));
 BUF_X1 input6 (.A(B1),
    .Z(net6));
 BUF_X1 input7 (.A(B2),
    .Z(net7));
 BUF_X1 input8 (.A(B3),
    .Z(net8));
 BUF_X1 input9 (.A(START),
    .Z(net9));
 assign CNTVCO2 = _083_;
 assign CNTVCON2 = _084_;
 assign READY = _099_;
 assign P7 = _172_;
 assign P6 = _173_;
 assign P5 = _174_;
 assign P4 = _175_;
 assign P3 = _176_;
 assign P2 = _177_;
 assign P1 = _178_;
 assign P0 = _179_;
endmodule
