<?php

namespace Tests\Unit;

use App\Irca\IrcaCalculator;
use App\Irca\ParameterLimit;
use App\Irca\RiskLevel;
use PHPUnit\Framework\TestCase;

class IrcaCalculatorTest extends TestCase
{
    private function limits(): array
    {
        return [
            new ParameterLimit('color', 'Color', 0, 15, 6),
            new ParameterLimit('turbiedad', 'Turbiedad', 0, 2, 15),
            new ParameterLimit('ph', 'pH', 6.5, 9.0, 1.5),
            new ParameterLimit('cloro', 'Cloro', 0.3, 2.0, 15),
            new ParameterLimit('coliformes', 'Coliformes', 0, 0, 15),
            new ParameterLimit('ecoli', 'E-coli', 0, 0, 25),
            new ParameterLimit('conductividad', 'Conductividad', 0, 1000),
        ];
    }

    /** @dataProvider levelBoundaries */
    public function testClassifyRespectsTheBoundariesOfEachLevel(float $irca, string $level)
    {
        $this->assertSame($level, RiskLevel::classify($irca));
    }

    public function levelBoundaries(): array
    {
        return [
            [0, RiskLevel::NONE], [5.0, RiskLevel::NONE], [5.04, RiskLevel::NONE], [5.05, RiskLevel::LOW],
            [5.1, RiskLevel::LOW], [14.0, RiskLevel::LOW], [14.1, RiskLevel::MEDIUM],
            [35.0, RiskLevel::MEDIUM], [35.1, RiskLevel::HIGH], [80.0, RiskLevel::HIGH],
            [80.1, RiskLevel::UNFEASIBLE], [100, RiskLevel::UNFEASIBLE],
        ];
    }

    public function testLimitsAreInclusiveAndAcceptDecimalComma()
    {
        $result = (new IrcaCalculator())->calculate(
            ['color' => '15', 'turbiedad' => '2', 'ph' => '6,5', 'cloro' => '0,3', 'coliformes' => '0', 'ecoli' => '0'],
            $this->limits()
        );

        $this->assertSame(0.0, $result->getIrca());
        $this->assertSame('APTO', $result->getVerdict());
    }

    public function testEveryParameterOutOfRangeIsUnfeasible()
    {
        $result = (new IrcaCalculator())->calculate(
            ['color' => '16', 'turbiedad' => '2.1', 'ph' => '9.1', 'cloro' => '2.1', 'coliformes' => '1', 'ecoli' => '1'],
            $this->limits()
        );

        $this->assertSame(100.0, $result->getIrca());
        $this->assertSame(RiskLevel::UNFEASIBLE, $result->getRiskLevel());
        $this->assertSame('NO APTO', $result->getVerdict());
    }

    public function testOnlyAnalyzedParametersCount()
    {
        // Incumple color (6) sobre color + E. coli analizados (31)
        $result = (new IrcaCalculator())->calculate(['color' => '20', 'ecoli' => '0', 'ph' => ''], $this->limits());

        $this->assertSame(19.4, $result->getIrca());
        $this->assertSame(RiskLevel::MEDIUM, $result->getRiskLevel());
    }

    public function testConductivityOnlyRaisesAnAlert()
    {
        $result = (new IrcaCalculator())->calculate(['conductividad' => '1001', 'ecoli' => '0'], $this->limits());

        $this->assertSame(0.0, $result->getIrca());
        $this->assertSame(['Conductividad fuera del límite aceptable.'], $result->getAlerts());
    }

    public function testWithoutScoredParametersThereIsNoIrca()
    {
        $result = (new IrcaCalculator())->calculate(['conductividad' => '10', 'color' => 'abc'], $this->limits());

        $this->assertNull($result->getIrca());
        $this->assertNull($result->getRiskLevel());
        $this->assertNull($result->getVerdict());
    }
}
